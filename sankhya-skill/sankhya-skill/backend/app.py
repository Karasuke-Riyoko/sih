"""
Flask application: REST API + static SPA host.

Security posture (relevant to the "secure, scalable, interoperable" requirement):
  * token-based sessions with server-side revocation and expiry
  * PBKDF2-SHA256 password storage, never plaintext
  * role-based access control - every /api/admin/* route is closed to learners
  * parameterised SQL throughout, no string-built queries
  * an append-only audit log of privileged and data-changing actions
  * upload size caps and an allow-list of file types for the assessment engine
"""

from __future__ import annotations

import functools
import json
import os
import secrets
import time
from datetime import datetime, timedelta, timezone

from flask import Flask, g, jsonify, request, send_from_directory

from . import db, igot
from .ai import analytics, assistant as assistant_mod, llm, mcq
from .ai.embeddings import get_index
from .ai.gap import analyse
from .ai.profiler import CompetencyProfiler, domain_summary, overall_score
from .ai.recommender import build_learning_path, score_courses, search
from .data.competencies import (COMPETENCIES, COMPETENCY_BY_ID, DOMAINS,
                                PROFICIENCY_LEVELS)
from .data.courses import COURSE_BY_ID
from .data.roles import DEPARTMENTS, ROLES, ROLE_BY_ID

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "frontend")
MAX_UPLOAD = 8 * 1024 * 1024
ALLOWED_EXT = {".txt", ".md", ".markdown", ".docx", ".pptx", ".pdf", ".html", ".htm",
               ".csv", ".tsv", ".json"}
SESSION_HOURS = 12

_profiler = None
_cache = {}          # official_id -> (stamp, payload)


def profiler():
    global _profiler
    if _profiler is None:
        _profiler = CompetencyProfiler()
    return _profiler


# ---------------------------------------------------------------------------------
#  Auth helpers
# ---------------------------------------------------------------------------------

def _token_from_request():
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return request.args.get("token")


def current_official():
    if hasattr(g, "official"):
        return g.official
    token = _token_from_request()
    if not token:
        g.official = None
        return None
    row = db.query(
        "SELECT o.* FROM sessions s JOIN officials o ON o.id = s.official_id "
        "WHERE s.token = ? AND s.expires_at > ?",
        (token, db.now_iso()), one=True)
    g.official = row
    return row


def login_required(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        if current_official() is None:
            return jsonify({"error": "authentication required"}), 401
        return fn(*a, **kw)
    return wrapper


def admin_required(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        o = current_official()
        if o is None:
            return jsonify({"error": "authentication required"}), 401
        if not o["is_admin"]:
            db.log(o["id"], "rbac.denied", request.path)
            return jsonify({"error": "administrator role required"}), 403
        return fn(*a, **kw)
    return wrapper


# ---------------------------------------------------------------------------------
#  Analysis cache
# ---------------------------------------------------------------------------------

def _stamp(official_id):
    row = db.query(
        "SELECT (SELECT updated_at FROM officials WHERE id = ?) AS u,"
        " (SELECT COUNT(*) FROM trainings WHERE official_id = ?) AS t,"
        " (SELECT COUNT(*) FROM enrolments WHERE official_id = ?) AS e,"
        " (SELECT IFNULL(MAX(updated_at),'') FROM competency_scores WHERE official_id = ?) AS c,"
        " (SELECT IFNULL(MAX(updated_at),'') FROM self_assessment WHERE official_id = ?) AS s",
        (official_id,) * 5, one=True)
    return json.dumps(row, sort_keys=True)


def analysis_for(official_id, force=False):
    """Profile + gap analysis + recommendations + path, cached until the data changes."""
    stamp = _stamp(official_id)
    cached = _cache.get(official_id)
    if cached and cached[0] == stamp and not force:
        return cached[1]

    row = db.official_by_id(official_id)
    payload = db.official_payload(row)
    enrols = db.enrolments_for(official_id)
    completed = [e["course_id"] for e in enrols if e["status"] == "completed"]
    in_progress = [e["course_id"] for e in enrols if e["status"] == "in_progress"]

    peers = db.query(
        "SELECT e.course_id, COUNT(*) n FROM enrolments e JOIN officials o "
        "ON o.id = e.official_id WHERE e.status='completed' AND o.role_id = ? "
        "AND o.id <> ? GROUP BY e.course_id",
        (row["role_id"], official_id))
    peer_completions = {p["course_id"]: p["n"] for p in peers}

    t0 = time.time()
    profile = profiler().build(payload)
    gaps = analyse(profile, payload)
    scored = score_courses(gaps, profile, payload, completed_ids=completed,
                           in_progress_ids=in_progress, peer_completions=peer_completions)
    path = build_learning_path(gaps, profile, scored)

    result = {
        "official": payload,
        "profile": profile,
        "domain_summary": domain_summary(profile),
        "overall_score": overall_score(profile),
        "analysis": gaps,
        "recommendations": scored,
        "path": path,
        "enrolments": enrols,
        "completed": len(completed),
        "hours": sum(e["hours"] or 0 for e in enrols if e["status"] == "completed"),
        "compute_ms": int((time.time() - t0) * 1000),
    }
    _cache[official_id] = (stamp, result)
    return result


def _slim_course(c):
    return {k: c[k] for k in ("id", "title", "provider", "source", "source_label", "level",
                              "duration_hours", "description", "languages", "modality",
                              "rating", "url", "competencies")}


def _slim_reco(r):
    return {
        "course_id": r["course_id"],
        "course": _slim_course(r["course"]),
        "match_percent": r["match_percent"],
        "score": r["score"],
        "covers": r["covers"],
        "components": r["components"],
        "reason": r["reason"],
        "in_progress": r["in_progress"],
        "sequence": r.get("sequence"),
        "expected_uplift": r.get("expected_uplift"),
    }


# ---------------------------------------------------------------------------------
#  Application factory
# ---------------------------------------------------------------------------------

def create_app():
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD
    app.json.sort_keys = False   # preserve deliberate ordering of dashboard series
    db.init_db()

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:")
        return resp

    # ----------------------------------------------------------------- meta
    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "time": db.now_iso(),
            "semantic_backend": get_index().backend,
            "llm": llm.status(),
            "igot": igot.status(),
            "officials": db.query("SELECT COUNT(*) n FROM officials", one=True)["n"],
        })

    @app.get("/api/framework")
    def framework():
        return jsonify({
            "domains": DOMAINS,
            "proficiency_levels": PROFICIENCY_LEVELS,
            "competencies": COMPETENCIES,
            "roles": [{k: r[k] for k in ("id", "name", "level", "group", "description",
                                         "critical", "next_roles")} for r in ROLES],
            "departments": DEPARTMENTS,
        })

    # ----------------------------------------------------------------- auth
    @app.post("/api/auth/login")
    def login():
        data = request.get_json(silent=True) or {}
        ident = (data.get("identifier") or "").strip()
        pwd = data.get("password") or ""
        row = db.official_by_login(ident) if ident else None
        if not row or not db.verify_password(pwd, row["password_hash"]):
            db.log(row["id"] if row else None, "auth.failed", ident)
            return jsonify({"error": "Invalid credentials"}), 401

        token = secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc)
                   + timedelta(hours=SESSION_HOURS)).isoformat(timespec="seconds")
        db.execute("INSERT INTO sessions (token, official_id, created_at, expires_at) "
                   "VALUES (?,?,?,?)", (token, row["id"], db.now_iso(), expires))
        db.log(row["id"], "auth.login")
        return jsonify({"token": token, "expires_at": expires, "user": _user_dto(row)})

    @app.post("/api/auth/logout")
    @login_required
    def logout():
        db.execute("DELETE FROM sessions WHERE token = ?", (_token_from_request(),))
        return jsonify({"ok": True})

    @app.get("/api/me")
    @login_required
    def me():
        return jsonify(_user_dto(current_official()))

    # -------------------------------------------------------------- profile
    @app.get("/api/me/profile")
    @login_required
    def my_profile():
        res = analysis_for(current_official()["id"])
        return jsonify({
            "official": res["official"],
            "profile": [
                {"competency_id": c["id"], "competency": c["name"], "domain": c["domain"],
                 "domain_name": DOMAINS[c["domain"]]["name"],
                 "colour": DOMAINS[c["domain"]]["colour"],
                 "description": c["description"],
                 **res["profile"][c["id"]]}
                for c in COMPETENCIES
            ],
            "domain_summary": res["domain_summary"],
            "overall_score": res["overall_score"],
            "compute_ms": res["compute_ms"],
        })

    @app.put("/api/me/profile")
    @login_required
    def update_profile():
        o = current_official()
        data = request.get_json(silent=True) or {}
        fields = ["designation", "department", "location", "qualification",
                  "specialisation", "current_assignment", "preferred_language"]
        sets, args = [], []
        for f in fields:
            if f in data:
                sets.append(f"{f} = ?")
                args.append(str(data[f])[:600])
        for f in ["years_experience", "years_in_role"]:
            if f in data:
                try:
                    sets.append(f"{f} = ?")
                    args.append(max(0.0, min(45.0, float(data[f]))))
                except (TypeError, ValueError):
                    pass
        if data.get("role_id") in ROLE_BY_ID:
            sets.append("role_id = ?")
            args.append(data["role_id"])
        if sets:
            sets.append("updated_at = ?")
            args.append(db.now_iso())
            args.append(o["id"])
            db.execute(f"UPDATE officials SET {', '.join(sets)} WHERE id = ?", args)

        if isinstance(data.get("trainings"), list):
            db.execute("DELETE FROM trainings WHERE official_id = ?", (o["id"],))
            for t in data["trainings"][:60]:
                db.execute("INSERT INTO trainings (official_id, course_id, title, year, notes) "
                           "VALUES (?,?,?,?,?)",
                           (o["id"], (t.get("course_id") or None),
                            str(t.get("title") or "")[:250],
                            int(t["year"]) if str(t.get("year", "")).isdigit() else None,
                            str(t.get("notes") or "")[:500]))

        if isinstance(data.get("self_assessment"), dict):
            for cid, lvl in list(data["self_assessment"].items())[:80]:
                if cid not in COMPETENCY_BY_ID:
                    continue
                try:
                    lvl = max(0.0, min(5.0, float(lvl)))
                except (TypeError, ValueError):
                    continue
                db.execute(
                    "INSERT INTO self_assessment (official_id, competency_id, level, updated_at) "
                    "VALUES (?,?,?,?) ON CONFLICT(official_id, competency_id) "
                    "DO UPDATE SET level = excluded.level, updated_at = excluded.updated_at",
                    (o["id"], cid, lvl, db.now_iso()))

        db.log(o["id"], "profile.update", sorted(data.keys()))
        _cache.pop(o["id"], None)
        return jsonify({"ok": True, "profile": analysis_for(o["id"], force=True)["domain_summary"]})

    # ----------------------------------------------------------------- gaps
    @app.get("/api/me/gaps")
    @login_required
    def my_gaps():
        res = analysis_for(current_official()["id"])
        return jsonify(res["analysis"])

    @app.get("/api/me/recommendations")
    @login_required
    def my_recommendations():
        res = analysis_for(current_official()["id"])
        limit = min(int(request.args.get("limit", 12)), 40)
        return jsonify({
            "recommendations": [_slim_reco(r) for r in res["recommendations"][:limit]],
            "weights": {"note": "hybrid score components are returned per item"},
        })

    @app.get("/api/me/path")
    @login_required
    def my_path():
        res = analysis_for(current_official()["id"])
        p = res["path"]
        return jsonify({
            **{k: p[k] for k in ("total_hours", "course_count", "igot_count", "tpac_count",
                                 "current_readiness", "projected_readiness",
                                 "readiness_uplift", "estimated_weeks")},
            "stages": [{"stage": s["stage"], "items": [_slim_reco(i) for i in s["items"]]}
                       for s in p["stages"]],
        })

    # ------------------------------------------------------------ catalogue
    @app.get("/api/catalogue")
    def catalogue():
        q = (request.args.get("q") or "").strip()
        source = request.args.get("source")
        level = request.args.get("level")
        items = igot.catalogue()
        if q:
            ranked = {c["course"]["id"]: c["similarity"] for c in search(q, top_k=40)}
            ql = q.lower()
            items = [c for c in items
                     if c["id"] in ranked or ql in c["title"].lower()
                     or ql in c["description"].lower()]
            items.sort(key=lambda c: -ranked.get(c["id"], 0.0))
        if source:
            items = [c for c in items if c["source"] == source]
        if level:
            items = [c for c in items if c["level"] == level]
        return jsonify({"count": len(items),
                        "courses": [_slim_course(c) for c in items[:80]],
                        "igot_status": igot.status()})

    @app.get("/api/catalogue/<course_id>")
    def course_detail(course_id):
        c = igot.get_course(course_id)
        if not c:
            return jsonify({"error": "not found"}), 404
        return jsonify({
            "course": _slim_course(c),
            "competencies": [
                {"competency_id": cid, "level": lvl,
                 "competency": COMPETENCY_BY_ID[cid]["name"] if cid in COMPETENCY_BY_ID else cid,
                 "domain": COMPETENCY_BY_ID[cid]["domain"] if cid in COMPETENCY_BY_ID else None}
                for cid, lvl in c["competencies"].items()
            ],
        })

    # ----------------------------------------------------------- enrolments
    @app.get("/api/me/enrolments")
    @login_required
    def my_enrolments():
        rows = db.enrolments_for(current_official()["id"])
        out = []
        for r in rows:
            c = COURSE_BY_ID.get(r["course_id"])
            out.append({**r, "course": _slim_course(c) if c else None})
        return jsonify({"enrolments": out})

    @app.post("/api/me/enrol")
    @login_required
    def enrol():
        o = current_official()
        data = request.get_json(silent=True) or {}
        cid = data.get("course_id")
        course = igot.get_course(cid) if cid else None
        if not course:
            return jsonify({"error": "unknown course"}), 400
        existing = db.query("SELECT id FROM enrolments WHERE official_id=? AND course_id=?",
                            (o["id"], cid), one=True)
        if existing:
            return jsonify({"ok": True, "message": "Already enrolled."})
        remote = igot.enrol(o["igot_user_id"] or o["emp_code"], cid)
        db.execute("INSERT INTO enrolments (official_id, course_id, status, enrolled_on, source)"
                   " VALUES (?,?,?,?,?)",
                   (o["id"], cid, "in_progress", db.now_iso(),
                    "igot" if remote.get("remote") else "platform"))
        db.log(o["id"], "enrol", cid)
        _cache.pop(o["id"], None)
        return jsonify({"ok": True, "message": remote["message"]})

    @app.post("/api/me/enrolments/<int:enrol_id>/progress")
    @login_required
    def update_progress(enrol_id):
        o = current_official()
        data = request.get_json(silent=True) or {}
        row = db.query("SELECT * FROM enrolments WHERE id=? AND official_id=?",
                       (enrol_id, o["id"]), one=True)
        if not row:
            return jsonify({"error": "not found"}), 404
        try:
            progress = max(0.0, min(100.0, float(data.get("progress", row["progress"]))))
        except (TypeError, ValueError):
            progress = row["progress"]
        course = COURSE_BY_ID.get(row["course_id"])
        hours = round((course["duration_hours"] if course else 0) * progress / 100.0, 1)
        status = "completed" if progress >= 100 else "in_progress"
        db.execute("UPDATE enrolments SET progress=?, hours=?, status=?, completed_on=? "
                   "WHERE id=?",
                   (progress, hours, status,
                    db.now_iso() if status == "completed" else None, enrol_id))

        # Completing a course raises the modelled competency levels it delivers.
        if status == "completed" and course:
            db.execute("INSERT INTO trainings (official_id, course_id, title, year) "
                       "VALUES (?,?,?,?)",
                       (o["id"], row["course_id"], course["title"],
                        datetime.now(timezone.utc).year))
            db.log(o["id"], "course.completed", row["course_id"])
        _cache.pop(o["id"], None)
        return jsonify({"ok": True, "status": status, "progress": progress})

    # ---------------------------------------------------- assessment engine
    @app.get("/api/assessments")
    @login_required
    def list_assessments():
        rows = db.query(
            "SELECT id, title, source_name, engine, score, created_at, submitted_at "
            "FROM assessments WHERE official_id = ? ORDER BY id DESC LIMIT 40",
            (current_official()["id"],))
        return jsonify({"assessments": rows})

    @app.post("/api/assessments/generate")
    @login_required
    def generate_assessment():
        o = current_official()
        text, source_name = "", "pasted text"

        if "file" in request.files:
            f = request.files["file"]
            ext = os.path.splitext(f.filename or "")[1].lower()
            if ext not in ALLOWED_EXT:
                return jsonify({"error": f"File type '{ext or 'unknown'}' is not allowed. "
                                         f"Allowed: {', '.join(sorted(ALLOWED_EXT))}"}), 400
            raw = f.read(MAX_UPLOAD + 1)
            if len(raw) > MAX_UPLOAD:
                return jsonify({"error": "File exceeds the 8 MB limit."}), 413
            try:
                text, how = mcq.extract_text(raw, f.filename)
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400
            source_name = f"{f.filename} ({how})"
            n = int(request.form.get("count", 10))
            difficulty = request.form.get("difficulty", "mixed")
            title = request.form.get("title") or f.filename
        else:
            data = request.get_json(silent=True) or {}
            text = data.get("text") or ""
            n = int(data.get("count", 10))
            difficulty = data.get("difficulty", "mixed")
            title = data.get("title") or "Quiz from pasted material"
            source_name = data.get("source_name") or source_name

        if len((text or "").split()) < 60:
            return jsonify({"error": "Provide at least ~60 words of material so the engine "
                                     "has something to work with."}), 400

        try:
            result = mcq.generate_questions(text, n=max(3, min(n, 25)),
                                            difficulty=difficulty, source_name=source_name)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        meta = {k: result[k] for k in ("engine", "warning", "source", "sentences_analysed",
                                       "words_analysed", "competencies", "difficulty_mix")}
        aid = db.execute(
            "INSERT INTO assessments (official_id, title, source_name, engine, "
            "questions_json, meta_json, created_at) VALUES (?,?,?,?,?,?,?)",
            (o["id"], title[:200], source_name[:250], result["engine"],
             json.dumps(result["questions"]), json.dumps(meta), db.now_iso()))
        db.log(o["id"], "assessment.generate", {"id": aid, "engine": result["engine"]})

        # Questions go to the client without the answer key.
        public = [{k: v for k, v in q.items()
                   if k not in ("answer_index", "answer", "explanation", "source_sentence")}
                  for q in result["questions"]]
        return jsonify({"assessment_id": aid, "questions": public, **meta})

    @app.post("/api/assessments/<int:aid>/submit")
    @login_required
    def submit_assessment(aid):
        o = current_official()
        row = db.query("SELECT * FROM assessments WHERE id=? AND official_id=?",
                       (aid, o["id"]), one=True)
        if not row:
            return jsonify({"error": "not found"}), 404
        responses = (request.get_json(silent=True) or {}).get("responses") or {}
        questions = json.loads(row["questions_json"])
        result = mcq.evaluate(questions, responses)

        db.execute("UPDATE assessments SET result_json=?, score=?, submitted_at=? WHERE id=?",
                   (json.dumps(result), result["score_percent"], db.now_iso(), aid))

        # Feed measured competency scores back into the profile - this is the loop that
        # makes recommendations improve as the officer learns.
        for cid, pct in result["competency_scores"].items():
            db.execute(
                "INSERT INTO competency_scores (official_id, competency_id, score, source, "
                "updated_at) VALUES (?,?,?,?,?) ON CONFLICT(official_id, competency_id) "
                "DO UPDATE SET score = (competency_scores.score + excluded.score)/2.0, "
                "source = excluded.source, updated_at = excluded.updated_at",
                (o["id"], cid, pct, f"assessment:{aid}", db.now_iso()))

        db.log(o["id"], "assessment.submit", {"id": aid, "score": result["score_percent"]})
        _cache.pop(o["id"], None)
        return jsonify(result)

    @app.get("/api/assessments/<int:aid>")
    @login_required
    def get_assessment(aid):
        o = current_official()
        row = db.query("SELECT * FROM assessments WHERE id=? AND official_id=?",
                       (aid, o["id"]), one=True)
        if not row:
            return jsonify({"error": "not found"}), 404
        return jsonify({
            "id": row["id"], "title": row["title"], "engine": row["engine"],
            "score": row["score"], "created_at": row["created_at"],
            "meta": json.loads(row["meta_json"] or "{}"),
            "result": json.loads(row["result_json"]) if row["result_json"] else None,
        })

    # ------------------------------------------------------------ assistant
    @app.post("/api/assistant")
    @login_required
    def assistant():
        o = current_official()
        message = (request.get_json(silent=True) or {}).get("message", "").strip()
        if not message:
            return jsonify({"error": "empty message"}), 400
        res = analysis_for(o["id"])
        context = {
            "name": o["name"],
            "role_name": res["analysis"]["role_name"],
            "department": o["department"],
            "role_readiness": res["analysis"]["role_readiness"],
            "promotion_readiness": res["analysis"]["promotion_readiness"],
            "next_roles": res["analysis"]["next_roles"],
            "top_gaps": res["analysis"]["top_gaps"],
            "path_courses": [{"course_id": i["course_id"], "reason": i["reason"]}
                             for s in res["path"]["stages"] for i in s["items"]],
            "completed_count": res["completed"],
            "learning_hours": round(res["hours"], 1),
        }
        out = assistant_mod.Assistant().answer(message, context)
        db.log(o["id"], "assistant.query", out["intent"])
        return jsonify(out)

    @app.get("/api/assistant/prompts")
    @login_required
    def assistant_prompts():
        return jsonify({"prompts": assistant_mod.SUGGESTED_PROMPTS})

    # ------------------------------------------------------- admin analytics
    def _all_records():
        records = []
        for row in db.all_officials():
            res = analysis_for(row["id"])
            records.append({"official": res["official"], "profile": res["profile"],
                            "analysis": res["analysis"], "completed": res["completed"],
                            "hours": res["hours"]})
        return records

    @app.get("/api/admin/overview")
    @admin_required
    def admin_overview():
        records = _all_records()
        enrols = db.all_enrolments()
        return jsonify({
            "workforce": analytics.workforce_summary(records),
            "effectiveness": analytics.training_effectiveness(records, enrols),
            "heatmap": analytics.domain_heatmap(records),
            "top_gaps": analytics.competency_distribution(records)[:12],
        })

    @app.get("/api/admin/competencies")
    @admin_required
    def admin_competencies():
        return jsonify({"competencies": analytics.competency_distribution(_all_records())})

    @app.get("/api/admin/forecast")
    @admin_required
    def admin_forecast():
        return jsonify(analytics.predict_skill_demand(_all_records(), db.all_enrolments()))

    @app.get("/api/admin/capacity-plan")
    @admin_required
    def admin_capacity():
        return jsonify(analytics.capacity_plan(_all_records(), db.all_enrolments()))

    @app.get("/api/admin/officials")
    @admin_required
    def admin_officials():
        rows = []
        for r in _all_records():
            o, a = r["official"], r["analysis"]
            rows.append({
                "id": o["id"], "name": o["name"], "emp_code": o["emp_code"],
                "role": a["role_name"], "role_id": o["role_id"],
                "department": o["department"],
                "readiness": a["role_readiness"],
                "promotion_readiness": a["promotion_readiness"],
                "critical_gaps": a["severity_counts"].get("critical", 0),
                "high_gaps": a["severity_counts"].get("high", 0),
                "completed": r["completed"], "hours": round(r["hours"], 1),
                "top_gap": a["top_gaps"][0]["competency"] if a["top_gaps"] else None,
            })
        rows.sort(key=lambda r: r["readiness"])
        return jsonify({"officials": rows})

    @app.get("/api/admin/audit")
    @admin_required
    def admin_audit():
        return jsonify({"events": db.query(
            "SELECT a.*, o.name FROM audit_log a LEFT JOIN officials o ON o.id=a.official_id "
            "ORDER BY a.id DESC LIMIT 100")})

    # ---------------------------------------------------------------- static
    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/<path:path>")
    def static_files(path):
        full = os.path.join(FRONTEND_DIR, path)
        if os.path.isfile(full):
            return send_from_directory(FRONTEND_DIR, path)
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.errorhandler(413)
    def too_large(_):
        return jsonify({"error": "Upload exceeds the 8 MB limit."}), 413

    return app


def _user_dto(row):
    return {
        "id": row["id"], "name": row["name"], "emp_code": row["emp_code"],
        "email": row["email"], "role_id": row["role_id"],
        "role_name": ROLE_BY_ID.get(row["role_id"], {}).get("name", row["role_id"]),
        "designation": row["designation"], "department": row["department"],
        "location": row["location"], "is_admin": bool(row["is_admin"]),
        "years_experience": row["years_experience"], "years_in_role": row["years_in_role"],
        "qualification": row["qualification"], "specialisation": row["specialisation"],
        "current_assignment": row["current_assignment"],
        "preferred_language": row["preferred_language"],
    }
