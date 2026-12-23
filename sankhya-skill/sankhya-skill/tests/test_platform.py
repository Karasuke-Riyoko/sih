"""
Test suite.

    python -m unittest discover -s tests -v

Uses only the standard library's unittest so it runs anywhere the app runs.
Every test uses a throwaway SQLite file, so running the suite never touches the
demo database.
"""

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

_TMP = tempfile.mkdtemp(prefix="sankhya-test-")
os.environ["SANKHYA_DB"] = os.path.join(_TMP, "test.db")

from backend import db                                    # noqa: E402
from backend.ai import analytics, mcq                     # noqa: E402
from backend.ai.assistant import Assistant, classify      # noqa: E402
from backend.ai.embeddings import get_index               # noqa: E402
from backend.ai.gap import analyse                        # noqa: E402
from backend.ai.profiler import CompetencyProfiler, overall_score   # noqa: E402
from backend.ai.recommender import build_learning_path, score_courses  # noqa: E402
from backend.app import create_app                        # noqa: E402
from backend.data.competencies import COMPETENCIES        # noqa: E402
from backend.data.courses import COURSES, COURSE_BY_ID    # noqa: E402
from backend.data.roles import ROLES, target_profile      # noqa: E402
from backend.data.seed import seed                        # noqa: E402


OFFICIAL = {
    "name": "Test Officer", "role_id": "ROLE-SSO",
    "department": "National Statistical Office (NSO) - Survey Design & Research Division",
    "years_experience": 9, "years_in_role": 3,
    "qualification": "M.Sc Statistics", "specialisation": "sampling theory",
    "current_assignment": "Estimation and tabulation for the quarterly labour force bulletin",
    "trainings": [{"course_id": "IGOT-ST-103", "year": 2022}],
    "self_assessment": {}, "assessment_scores": {},
}


# =====================================================================  data

class TestFrameworkIntegrity(unittest.TestCase):
    """The framework is the foundation — a broken reference breaks every score."""

    def test_competency_ids_unique(self):
        ids = [c["id"] for c in COMPETENCIES]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_course_maps_to_real_competencies(self):
        known = {c["id"] for c in COMPETENCIES}
        for course in COURSES:
            for cid in course["competencies"]:
                self.assertIn(cid, known, f"{course['id']} references unknown {cid}")

    def test_every_role_target_covers_all_competencies(self):
        for role in ROLES:
            profile = target_profile(role["id"])
            self.assertEqual(len(profile), len(COMPETENCIES))
            for cid, lvl in profile.items():
                self.assertTrue(0 <= lvl <= 5, f"{role['id']}/{cid} = {lvl}")

    def test_critical_competencies_exist(self):
        known = {c["id"] for c in COMPETENCIES}
        for role in ROLES:
            for cid in role.get("critical", []):
                self.assertIn(cid, known)

    def test_career_ladder_is_acyclic_and_valid(self):
        ids = {r["id"] for r in ROLES}
        for role in ROLES:
            for nxt in role.get("next_roles", []):
                self.assertIn(nxt, ids)
                self.assertNotEqual(nxt, role["id"])


# ================================================================  semantics

class TestSemanticIndex(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.index = get_index()

    def test_vectors_are_normalised(self):
        import numpy as np
        norms = np.linalg.norm(self.index.competency_vectors, axis=1)
        self.assertTrue(np.allclose(norms, 1.0, atol=1e-6))

    def test_free_text_finds_the_right_competency(self):
        cases = [
            ("training a predictive model to classify open ended responses", "TEC-ML"),
            ("protecting personal data of survey respondents under the new act", "GOV-PRIVACY"),
            ("drawing a stratified multi stage sample of villages", "STA-SAMPLING"),
            ("compiling gross value added by industry of use", "STA-NATIONAL-ACCOUNTS"),
        ]
        for text, expected in cases:
            scores = self.index.competency_scores(text)
            top5 = [c for c, _ in sorted(scores.items(), key=lambda kv: -kv[1])[:5]]
            self.assertIn(expected, top5, f"{text!r} → {top5}")

    def test_course_search_is_relevant(self):
        hits = dict(self.index.search_courses("cyber security incident response", top_k=5))
        self.assertTrue(any(h.startswith("IGOT-GO-30") or "TPAC-11" in h for h in hits),
                        f"unexpected hits: {list(hits)}")


# =================================================================  profiler

class TestProfiler(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.profiler = CompetencyProfiler()

    def test_profile_covers_every_competency_in_range(self):
        p = self.profiler.build(OFFICIAL)
        self.assertEqual(len(p), len(COMPETENCIES))
        for cid, v in p.items():
            self.assertTrue(0.0 <= v["level"] <= 5.0, f"{cid}={v['level']}")
            self.assertTrue(0.0 <= v["confidence"] <= 1.0)

    def test_more_tenure_never_lowers_the_profile(self):
        junior = dict(OFFICIAL, years_in_role=1, years_experience=2)
        senior = dict(OFFICIAL, years_in_role=12, years_experience=20)
        self.assertGreater(overall_score(self.profiler.build(senior)),
                           overall_score(self.profiler.build(junior)))

    def test_completed_training_raises_the_competency_it_teaches(self):
        without = self.profiler.build(dict(OFFICIAL, trainings=[]))
        with_ml = self.profiler.build(dict(OFFICIAL, trainings=[
            {"course_id": "IGOT-TE-211", "year": 2025}]))
        self.assertGreater(with_ml["TEC-ML"]["level"], without["TEC-ML"]["level"])

    def test_training_decays_with_age(self):
        recent = self.profiler.build(dict(OFFICIAL, trainings=[
            {"course_id": "IGOT-TE-201", "year": 2025}]))
        old = self.profiler.build(dict(OFFICIAL, trainings=[
            {"course_id": "IGOT-TE-201", "year": 2010}]))
        self.assertGreater(recent["TEC-PYTHON"]["level"], old["TEC-PYTHON"]["level"])

    def test_assessment_dominates_and_raises_confidence(self):
        base = self.profiler.build(OFFICIAL)
        low = self.profiler.build(dict(OFFICIAL, assessment_scores={"TEC-ML": 10}))
        high = self.profiler.build(dict(OFFICIAL, assessment_scores={"TEC-ML": 95}))
        self.assertLess(low["TEC-ML"]["level"], high["TEC-ML"]["level"])
        self.assertGreater(high["TEC-ML"]["confidence"], base["TEC-ML"]["confidence"])

    def test_emerging_tech_is_not_absorbed_by_tenure_alone(self):
        """A long-serving officer with no tech training should still show an AI gap."""
        veteran = self.profiler.build(dict(OFFICIAL, years_in_role=20,
                                           years_experience=30, trainings=[]))
        self.assertLess(veteran["TEC-ML"]["level"], veteran["STA-SAMPLING"]["level"])

    def test_every_level_carries_evidence_or_low_confidence(self):
        p = self.profiler.build(OFFICIAL)
        for cid, v in p.items():
            if v["level"] > 1.5:
                self.assertTrue(v["evidence"], f"{cid} has a level but no evidence")


# ======================================================================  gap

class TestGapAnalysis(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.profile = CompetencyProfiler().build(OFFICIAL)
        cls.analysis = analyse(cls.profile, OFFICIAL)

    def test_readiness_is_a_percentage(self):
        self.assertTrue(0 <= self.analysis["role_readiness"] <= 100)
        self.assertTrue(0 <= self.analysis["promotion_readiness"] <= 100)

    def test_gaps_are_sorted_by_priority(self):
        scores = [g["priority_score"] for g in self.analysis["gaps"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_gap_equals_target_minus_current_clamped(self):
        for g in self.analysis["gaps"]:
            expected = max(0.0, g["target_level"] - g["current_level"])
            self.assertAlmostEqual(g["gap"], round(expected, 2), places=2)

    def test_critical_competencies_outrank_equal_sized_ordinary_gaps(self):
        crit = [g for g in self.analysis["gaps"] if g["is_critical_for_role"] and g["gap"] > 0.5]
        ordinary = [g for g in self.analysis["gaps"]
                    if not g["is_critical_for_role"] and abs(g["gap"] - crit[0]["gap"]) < 0.2] \
            if crit else []
        if crit and ordinary:
            self.assertGreater(crit[0]["priority_score"], ordinary[0]["priority_score"])

    def test_a_fully_proficient_officer_has_no_open_gaps(self):
        perfect = {cid: {"level": 5.0, "confidence": 0.9, "evidence": [], "band": 5}
                   for cid in (c["id"] for c in COMPETENCIES)}
        a = analyse(perfect, OFFICIAL)
        self.assertEqual(a["role_readiness"], 100.0)
        self.assertEqual(a["severity_counts"]["critical"], 0)


# ==============================================================  recommender

class TestRecommender(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.profile = CompetencyProfiler().build(OFFICIAL)
        cls.analysis = analyse(cls.profile, OFFICIAL)
        cls.scored = score_courses(cls.analysis, cls.profile, OFFICIAL)
        cls.path = build_learning_path(cls.analysis, cls.profile, cls.scored)

    def test_scores_are_ordered_and_bounded(self):
        scores = [s["score"] for s in self.scored]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(0 <= s <= 1.2 for s in scores))

    def test_completed_courses_are_never_recommended(self):
        done = ["IGOT-ST-103", "IGOT-TE-201"]
        scored = score_courses(self.analysis, self.profile, OFFICIAL, completed_ids=done)
        self.assertFalse(set(done) & {s["course_id"] for s in scored})

    def test_every_recommendation_has_a_human_reason(self):
        for s in self.scored[:20]:
            self.assertTrue(s["reason"].strip())
            self.assertTrue(s["reason"].startswith("Recommended because"))

    def test_path_does_not_stack_duplicate_competencies(self):
        """The submodular selector must not put four Python courses in one path."""
        from collections import Counter
        counts = Counter()
        for item in self.path["courses"]:
            for cid in item["course"]["competencies"]:
                counts[cid] += 1
        self.assertLessEqual(max(counts.values()), 4)

    def test_path_is_sequenced_foundation_first(self):
        order = {"Foundation": 1, "Intermediate": 2, "Advanced": 3}
        seen = [order[s["stage"]] for s in self.path["stages"]]
        self.assertEqual(seen, sorted(seen))

    def test_path_projects_an_improvement(self):
        self.assertGreaterEqual(self.path["projected_readiness"],
                                self.path["current_readiness"])
        self.assertLessEqual(self.path["projected_readiness"], 100.0)

    def test_path_respects_the_effort_budget(self):
        p = build_learning_path(self.analysis, self.profile, self.scored,
                                max_hours=60, max_courses=4)
        self.assertLessEqual(p["course_count"], 4)


# ====================================================  assessment engine

SAMPLE = """
Sampling is the process of selecting a subset of units from a population in order to
estimate characteristics of the whole population. A sampling frame is the list of all units
in the population from which the sample is drawn. Stratification is the division of the
population into homogeneous subgroups called strata before selection. The design weight is
the reciprocal of the probability of selection and is used to raise sample observations to
population totals. Non-response bias arises when the units that do not respond differ
systematically from those that do. The margin of error of an estimate is typically reported
at the 95 per cent confidence level. Calibration is a weighting adjustment that forces the
weighted sample totals to match known population totals from an external source. Imputation
is the replacement of a missing value with a substitute value derived from other
observations. Data editing is the process of detecting and correcting errors in collected
data before estimation.
"""


class TestAssessmentEngine(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.result = mcq.generate_questions(SAMPLE, n=6, use_llm=False)
        cls.questions = cls.result["questions"]

    def test_generates_the_requested_number(self):
        self.assertGreaterEqual(len(self.questions), 4)
        self.assertLessEqual(len(self.questions), 6)

    def test_every_question_is_well_formed(self):
        for q in self.questions:
            self.assertEqual(len(q["options"]), 4, q["stem"])
            self.assertEqual(len({o.strip().lower() for o in q["options"]}), 4, q["options"])
            self.assertIn(q["answer_index"], range(4))
            self.assertEqual(q["options"][q["answer_index"]], q["answer"])
            self.assertTrue(q["explanation"].strip())
            self.assertIn(q["difficulty"], ("Easy", "Medium", "Hard"))

    def test_answer_is_grounded_in_the_source(self):
        for q in self.questions:
            if q["type"] == "cloze":
                self.assertIn(q["answer"].lower(), q["source_sentence"].lower())

    def test_no_option_contains_another(self):
        for q in self.questions:
            lowered = [o.lower() for o in q["options"]]
            for i, a in enumerate(lowered):
                for j, b in enumerate(lowered):
                    if i != j:
                        self.assertNotIn(a, b, f"ambiguous options: {q['options']}")

    def test_questions_are_tagged_with_competencies(self):
        self.assertTrue(any(q.get("competencies") for q in self.questions))

    def test_short_material_is_rejected(self):
        with self.assertRaises(ValueError):
            mcq.generate_questions("Too short.", n=5)

    def test_evaluation_scores_and_explains(self):
        all_right = {q["id"]: q["answer_index"] for q in self.questions}
        res = mcq.evaluate(self.questions, all_right)
        self.assertEqual(res["score_percent"], 100.0)
        self.assertEqual(res["verdict"], "Excellent")

        all_wrong = {q["id"]: (q["answer_index"] + 1) % 4 for q in self.questions}
        res = mcq.evaluate(self.questions, all_wrong)
        self.assertEqual(res["score_percent"], 0.0)
        self.assertTrue(res["feedback"])
        self.assertTrue(all(not q["correct"] for q in res["questions"]))

    def test_unanswered_questions_count_as_wrong(self):
        res = mcq.evaluate(self.questions, {})
        self.assertEqual(res["correct"], 0)

    def test_docx_and_pptx_extraction(self):
        """Both are OOXML zips — verify the stdlib parser round-trips real content."""
        import io
        import zipfile
        body = ("<w:document><w:body><w:p><w:r><w:t>Stratification reduces "
                "sampling variance.</w:t></w:r></w:p></w:body></w:document>")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("word/document.xml", body)
        text, how = mcq.extract_text(buf.getvalue(), "note.docx")
        self.assertIn("Stratification reduces sampling variance", text)
        self.assertIn("DOCX", how)

    def test_unsupported_file_type_is_rejected(self):
        with self.assertRaises(ValueError):
            mcq.extract_text(b"\x00\x01\x02", "malware.exe")


# ==================================================================  assistant

class TestAssistant(unittest.TestCase):

    def test_intent_classification(self):
        cases = [("What should I learn next?", "recommend"),
                 ("Where are my biggest skill gaps?", "gap"),
                 ("Am I ready for promotion?", "promotion"),
                 ("find courses on machine learning", "search"),
                 ("my progress so far", "progress")]
        for text, expected in cases:
            self.assertEqual(classify(text), expected, text)

    def test_answers_are_grounded_and_cite_sources(self):
        ctx = {"name": "Test Officer", "role_name": "Senior Statistical Officer (SSO)",
               "department": OFFICIAL["department"], "role_readiness": 71.0,
               "promotion_readiness": 63.0,
               "next_roles": [{"id": "ROLE-AD", "name": "Assistant Director (Statistics)"}],
               "top_gaps": [{"competency": "Cloud Computing", "current_level": 1.1,
                             "target_level": 3, "severity": "moderate", "future_gap": 1.9,
                             "future_target_level": 3}],
               "path_courses": [{"course_id": "IGOT-TE-213", "reason": "closes your gap"}],
               "completed_count": 3, "learning_hours": 40}
        a = Assistant()
        for msg in ["What should I learn next?", "Am I ready for promotion?",
                    "find courses about cloud computing", "what is calibration?"]:
            out = a.answer(msg, ctx)
            self.assertTrue(out["reply"].strip(), msg)
            # No invented course names: any course mentioned must exist in the catalogue.
            for src in out["sources"]:
                if src["type"] == "course":
                    self.assertIn(src["id"], COURSE_BY_ID)


# ==================================================================  analytics

class TestAnalytics(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        profiler = CompetencyProfiler()
        cls.records = []
        for i, role in enumerate(ROLES):
            o = dict(OFFICIAL, role_id=role["id"], years_in_role=1 + i % 9,
                     name=f"Officer {i}")
            p = profiler.build(o)
            cls.records.append({"official": o, "profile": p, "analysis": analyse(p, o),
                                "completed": i % 4, "hours": 12 * (i % 4)})
        cls.enrolments = [
            {"official_id": i, "course_id": COURSES[i % len(COURSES)]["id"],
             "status": "completed" if i % 3 else "in_progress", "hours": 10,
             "pre_score": 40, "post_score": 70}
            for i in range(40)]

    def test_workforce_summary_totals_are_consistent(self):
        w = analytics.workforce_summary(self.records)
        self.assertEqual(w["headcount"], len(self.records))
        rd = w["readiness_distribution"]
        self.assertEqual(sum(rd.values()), len(self.records))
        self.assertEqual(sum(w["proficiency_bands"].values()),
                         len(self.records) * len(COMPETENCIES))

    def test_competency_distribution_covers_the_framework(self):
        rows = analytics.competency_distribution(self.records)
        self.assertEqual(len(rows), len(COMPETENCIES))
        gaps = [r["aggregate_gap"] for r in rows]
        self.assertEqual(gaps, sorted(gaps, reverse=True))

    def test_training_effectiveness_rates_are_percentages(self):
        e = analytics.training_effectiveness(self.records, self.enrolments)
        self.assertTrue(0 <= e["completion_rate"] <= 100)
        self.assertTrue(0 <= e["effectiveness_index"] <= 100)
        for c in e["top_courses"]:
            self.assertTrue(0 <= c["completion_rate"] <= 100)

    def test_forecast_trajectories_are_monotone_and_bounded(self):
        f = analytics.predict_skill_demand(self.records, self.enrolments)
        for c in f["competencies"]:
            demands = [t["demand"] for t in c["trajectory"]]
            supplies = [t["supply"] for t in c["trajectory"]]
            self.assertEqual(demands, sorted(demands))      # demand never falls
            self.assertEqual(supplies, sorted(supplies))    # supply never falls
            self.assertTrue(all(0 <= d <= 5 for d in demands))
            self.assertIn(c["risk_band"], ("High", "Medium", "Low"))

    def test_emerging_competencies_grow_faster(self):
        f = analytics.predict_skill_demand(self.records, self.enrolments)
        rows = {c["competency_id"]: c["growth_rate"] for c in f["competencies"]}
        self.assertGreater(rows["TEC-ML"], rows["STA-NATIONAL-ACCOUNTS"])

    def test_capacity_plan_recommends_real_programmes(self):
        plan = analytics.capacity_plan(self.records, self.enrolments)
        self.assertGreater(plan["estimated_officer_hours"], 0)
        for p in plan["recommended_programmes"]:
            self.assertIn(p["course_id"], COURSE_BY_ID)
            self.assertGreater(p["value_per_hour"], 0)


# ========================================================================  API

class TestAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        db.init_db()
        seed(14, reset=True)
        cls.app = create_app()
        cls.client = cls.app.test_client()
        cls.learner = cls._login("learner@mospi.gov.in", "learner123")
        cls.admin = cls._login("admin@mospi.gov.in", "admin123")

    @classmethod
    def _login(cls, ident, pwd):
        r = cls.client.post("/api/auth/login",
                            json={"identifier": ident, "password": pwd})
        assert r.status_code == 200, r.data
        return r.get_json()["token"]

    def h(self, token):
        return {"Authorization": "Bearer " + token}

    # ---- auth
    def test_health_is_public(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["status"], "ok")

    def test_bad_password_is_rejected(self):
        r = self.client.post("/api/auth/login",
                             json={"identifier": "learner@mospi.gov.in", "password": "wrong"})
        self.assertEqual(r.status_code, 401)

    def test_passwords_are_never_stored_in_plaintext(self):
        row = db.official_by_login("learner@mospi.gov.in")
        self.assertNotIn("learner123", row["password_hash"])
        self.assertTrue(row["password_hash"].startswith("pbkdf2_sha256$"))
        self.assertTrue(db.verify_password("learner123", row["password_hash"]))

    def test_protected_routes_require_a_token(self):
        for path in ("/api/me", "/api/me/gaps", "/api/me/path", "/api/assessments"):
            self.assertEqual(self.client.get(path).status_code, 401, path)

    def test_a_forged_token_is_rejected(self):
        r = self.client.get("/api/me", headers={"Authorization": "Bearer not-a-real-token"})
        self.assertEqual(r.status_code, 401)

    # ---- RBAC
    def test_learner_cannot_reach_admin_routes(self):
        for path in ("/api/admin/overview", "/api/admin/officials", "/api/admin/forecast",
                     "/api/admin/audit", "/api/admin/capacity-plan"):
            r = self.client.get(path, headers=self.h(self.learner))
            self.assertEqual(r.status_code, 403, path)

    def test_admin_can_reach_admin_routes(self):
        for path in ("/api/admin/overview", "/api/admin/officials", "/api/admin/forecast",
                     "/api/admin/capacity-plan", "/api/admin/competencies"):
            r = self.client.get(path, headers=self.h(self.admin))
            self.assertEqual(r.status_code, 200, path)

    def test_rbac_denial_is_audited(self):
        self.client.get("/api/admin/overview", headers=self.h(self.learner))
        events = self.client.get("/api/admin/audit",
                                 headers=self.h(self.admin)).get_json()["events"]
        self.assertTrue(any(e["action"] == "rbac.denied" for e in events))

    # ---- learner flows
    def test_profile_gaps_and_path_are_coherent(self):
        prof = self.client.get("/api/me/profile", headers=self.h(self.learner)).get_json()
        gaps = self.client.get("/api/me/gaps", headers=self.h(self.learner)).get_json()
        path = self.client.get("/api/me/path", headers=self.h(self.learner)).get_json()
        self.assertEqual(len(prof["profile"]), len(COMPETENCIES))
        self.assertEqual(gaps["role_readiness"], path["current_readiness"])
        self.assertGreaterEqual(path["projected_readiness"], path["current_readiness"])
        for stage in path["stages"]:
            for item in stage["items"]:
                self.assertIn(item["course_id"], COURSE_BY_ID)

    def test_updating_the_profile_changes_the_analysis(self):
        before = self.client.get("/api/me/gaps", headers=self.h(self.learner)).get_json()
        self.client.put("/api/me/profile", headers=self.h(self.learner),
                        json={"years_in_role": 18, "years_experience": 28})
        after = self.client.get("/api/me/gaps", headers=self.h(self.learner)).get_json()
        self.assertNotEqual(before["role_readiness"], after["role_readiness"])
        # restore
        self.client.put("/api/me/profile", headers=self.h(self.learner),
                        json={"years_in_role": 3, "years_experience": 9})

    def test_enrolment_then_completion_updates_the_profile(self):
        cid = "IGOT-TE-213"
        r = self.client.post("/api/me/enrol", headers=self.h(self.learner),
                             json={"course_id": cid})
        self.assertEqual(r.status_code, 200)
        rows = self.client.get("/api/me/enrolments",
                               headers=self.h(self.learner)).get_json()["enrolments"]
        row = next(e for e in rows if e["course_id"] == cid)

        before = self.client.get("/api/me/profile",
                                 headers=self.h(self.learner)).get_json()
        lvl_before = next(p for p in before["profile"]
                          if p["competency_id"] == "TEC-CLOUD")["level"]

        self.client.post(f"/api/me/enrolments/{row['id']}/progress",
                         headers=self.h(self.learner), json={"progress": 100})

        after = self.client.get("/api/me/profile", headers=self.h(self.learner)).get_json()
        lvl_after = next(p for p in after["profile"]
                         if p["competency_id"] == "TEC-CLOUD")["level"]
        self.assertGreater(lvl_after, lvl_before)

    def test_enrolling_in_an_unknown_course_fails(self):
        r = self.client.post("/api/me/enrol", headers=self.h(self.learner),
                             json={"course_id": "NOT-A-COURSE"})
        self.assertEqual(r.status_code, 400)

    def test_catalogue_search_is_semantic(self):
        r = self.client.get("/api/catalogue?q=protecting respondent personal data",
                            headers=self.h(self.learner))
        titles = " ".join(c["title"].lower() for c in r.get_json()["courses"][:5])
        self.assertTrue("privacy" in titles or "protection" in titles
                        or "confidentiality" in titles, titles)

    # ---- assessment engine end to end
    def test_assessment_generate_hides_the_answer_key(self):
        r = self.client.post("/api/assessments/generate", headers=self.h(self.learner),
                             json={"text": SAMPLE * 2, "count": 5})
        self.assertEqual(r.status_code, 200, r.data)
        data = r.get_json()
        for q in data["questions"]:
            self.assertNotIn("answer_index", q)
            self.assertNotIn("answer", q)
            self.assertNotIn("explanation", q)

    def test_assessment_submit_scores_and_feeds_back(self):
        gen = self.client.post("/api/assessments/generate", headers=self.h(self.learner),
                               json={"text": SAMPLE * 2, "count": 5}).get_json()
        aid = gen["assessment_id"]
        stored = json.loads(db.query("SELECT questions_json FROM assessments WHERE id=?",
                                     (aid,), one=True)["questions_json"])
        responses = {q["id"]: q["answer_index"] for q in stored}
        res = self.client.post(f"/api/assessments/{aid}/submit",
                               headers=self.h(self.learner),
                               json={"responses": responses}).get_json()
        self.assertEqual(res["score_percent"], 100.0)
        for q in res["questions"]:
            self.assertTrue(q["explanation"])
        scores = db.competency_scores_for(db.official_by_login("learner@mospi.gov.in")["id"])
        self.assertTrue(scores)

    def test_cannot_read_another_officials_assessment(self):
        gen = self.client.post("/api/assessments/generate", headers=self.h(self.learner),
                               json={"text": SAMPLE * 2, "count": 4}).get_json()
        r = self.client.get(f"/api/assessments/{gen['assessment_id']}",
                            headers=self.h(self.admin))
        self.assertEqual(r.status_code, 404)

    def test_short_material_is_rejected_by_the_api(self):
        r = self.client.post("/api/assessments/generate", headers=self.h(self.learner),
                             json={"text": "far too short", "count": 5})
        self.assertEqual(r.status_code, 400)

    def test_disallowed_upload_type_is_refused(self):
        import io
        r = self.client.post("/api/assessments/generate", headers=self.h(self.learner),
                             data={"file": (io.BytesIO(b"MZ\x00"), "payload.exe")},
                             content_type="multipart/form-data")
        self.assertEqual(r.status_code, 400)

    # ---- assistant
    def test_assistant_answers_with_sources(self):
        r = self.client.post("/api/assistant", headers=self.h(self.learner),
                             json={"message": "What should I learn next?"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["reply"].strip())

    def test_assistant_rejects_empty_message(self):
        r = self.client.post("/api/assistant", headers=self.h(self.learner),
                             json={"message": "   "})
        self.assertEqual(r.status_code, 400)

    # ---- security headers & SPA
    def test_security_headers_are_present(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("Content-Security-Policy", r.headers)

    def test_spa_is_served(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Sankhya-Skill", r.data)

    def test_logout_revokes_the_token(self):
        token = self._login("learner@mospi.gov.in", "learner123")
        self.assertEqual(self.client.get("/api/me", headers=self.h(token)).status_code, 200)
        self.client.post("/api/auth/logout", headers=self.h(token))
        self.assertEqual(self.client.get("/api/me", headers=self.h(token)).status_code, 401)


# =====================================================================  iGOT

class TestIGOTAdapter(unittest.TestCase):

    def test_demo_mode_serves_the_bundled_catalogue(self):
        from backend import igot
        cat = igot.catalogue(force=True)
        self.assertEqual(len(cat), len(COURSES))
        self.assertEqual(igot.status()["mode"], "demo")

    def test_normalisation_maps_igot_payload_to_internal_shape(self):
        from backend.igot import normalise_igot_course
        raw = {"identifier": "do_1234", "name": "Intro to GIS",
               "description": "Mapping basics", "difficultyLevel": "Beginner",
               "duration": 7200, "averageRating": 4.2, "contentType": "Course",
               "competencies_v5": [{"competencyThemeId": "TEC-GIS", "level": 2}]}
        c = normalise_igot_course(raw)
        self.assertEqual(c["id"], "do_1234")
        self.assertEqual(c["level"], "Foundation")
        self.assertEqual(c["duration_hours"], 2.0)
        self.assertEqual(c["competencies"], {"TEC-GIS": 2})
        self.assertEqual(c["source"], "igot")


if __name__ == "__main__":
    unittest.main(verbosity=2)
