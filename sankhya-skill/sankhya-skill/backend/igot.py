"""
iGOT Karmayogi integration adapter.

The platform talks to iGOT through this one module, so switching between the offline
demo catalogue and the live Karmayogi APIs is a configuration change, not a code change.

    IGOT_MODE      = demo | live          (default: demo)
    IGOT_BASE_URL  = https://igotkarmayogi.gov.in/api
    IGOT_API_KEY   = <key issued to the department>
    IGOT_ORG_ID    = <organisation / MDO identifier>

In `live` mode the adapter calls the Karmayogi content and progress endpoints and
**normalises** every response into the internal course record shape defined in
`backend/data/courses.py` - the rest of the platform never sees an iGOT payload. If a
live call fails, the adapter falls back to the cached demo catalogue and flags the
degradation rather than taking the whole platform down, which is the behaviour a
government service is expected to have when an upstream dependency is unavailable.

Endpoints modelled (per the Karmayogi content/progress API surface):
    GET  /content/v1/search          -> course catalogue
    POST /course/v1/enrol            -> enrol a user in a course
    GET  /course/v1/user/enrolment   -> enrolment + completion status
    POST /user/v1/competency/update  -> push updated competency scores back to iGOT
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

from .data.courses import COURSES, COURSE_BY_ID

_CACHE = {"catalogue": None, "fetched_at": 0.0, "degraded": False, "error": None}
_TTL = 900  # seconds


def mode() -> str:
    return (os.environ.get("IGOT_MODE") or "demo").strip().lower()


def _cfg():
    return (os.environ.get("IGOT_BASE_URL", "").rstrip("/"),
            os.environ.get("IGOT_API_KEY", ""),
            os.environ.get("IGOT_ORG_ID", ""))


def status() -> dict:
    base, key, org = _cfg()
    return {
        "mode": mode(),
        "connected": mode() == "live" and bool(base and key),
        "base_url": base or None,
        "org_id": org or None,
        "degraded": _CACHE["degraded"],
        "last_error": _CACHE["error"],
        "catalogue_size": len(catalogue()),
        "note": ("Live iGOT Karmayogi APIs." if mode() == "live" else
                 "Demo catalogue: a representative iGOT Karmayogi + NSSTA TPAC "
                 "corpus bundled with the application. Set IGOT_MODE=live with "
                 "credentials to switch to the real content API."),
    }


def _request(path, payload=None, method="GET", timeout=12):
    base, key, org = _cfg()
    if not base or not key:
        raise RuntimeError("iGOT credentials not configured")
    url = f"{base}{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
        "x-authenticated-user-orgid": org,
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


# ---------------------------------------------------------------------------------
#  Normalisation
# ---------------------------------------------------------------------------------

_LEVEL_MAP = {"beginner": "Foundation", "basic": "Foundation", "foundation": "Foundation",
              "intermediate": "Intermediate", "advanced": "Advanced", "expert": "Advanced"}


def normalise_igot_course(raw: dict) -> dict:
    """Map an iGOT content object onto the internal course record shape."""
    duration = raw.get("duration") or raw.get("expectedDuration") or 0
    try:
        duration_hours = round(float(duration) / 3600.0, 1) if float(duration) > 500 \
            else float(duration)
    except (TypeError, ValueError):
        duration_hours = 8.0

    competencies = {}
    for c in raw.get("competencies_v5") or raw.get("competencies") or []:
        cid = (c.get("competencyThemeId") or c.get("id") or "").strip()
        if cid:
            try:
                competencies[cid] = int(c.get("level") or 3)
            except (TypeError, ValueError):
                competencies[cid] = 3

    return {
        "id": raw.get("identifier") or raw.get("id"),
        "title": raw.get("name") or raw.get("title") or "Untitled",
        "provider": raw.get("source") or raw.get("organisation", ["iGOT Karmayogi"])[0]
        if isinstance(raw.get("organisation"), list) else
        (raw.get("source") or "iGOT Karmayogi"),
        "source": "igot",
        "source_label": "iGOT Karmayogi",
        "level": _LEVEL_MAP.get(str(raw.get("difficultyLevel", "")).lower(), "Intermediate"),
        "duration_hours": duration_hours or 8.0,
        "description": (raw.get("description") or raw.get("purpose") or "").strip(),
        "competencies": competencies,
        "languages": raw.get("language") or ["English"],
        "modality": raw.get("contentType") or "Self-paced",
        "rating": float(raw.get("averageRating") or 4.0),
        "url": f"https://igotkarmayogi.gov.in/course/{raw.get('identifier', '')}",
    }


# ---------------------------------------------------------------------------------
#  Public API used by the rest of the platform
# ---------------------------------------------------------------------------------

def catalogue(force: bool = False):
    """Full learning catalogue: iGOT courses + NSSTA TPAC programmes."""
    now = time.time()
    if not force and _CACHE["catalogue"] and now - _CACHE["fetched_at"] < _TTL:
        return _CACHE["catalogue"]

    tpac = [c for c in COURSES if c["source"] == "nssta_tpac"]

    if mode() == "live":
        try:
            data = _request("/content/v1/search", {
                "request": {"filters": {"primaryCategory": ["Course", "Curriculum Course"],
                                        "status": ["Live"]},
                            "limit": 500}}, method="POST")
            raw = (data.get("result", {}).get("content")
                   or data.get("result", {}).get("Course") or [])
            igot = [normalise_igot_course(r) for r in raw]
            igot = [c for c in igot if c["id"] and c["title"]]
            if igot:
                _CACHE.update(catalogue=igot + tpac, fetched_at=now,
                              degraded=False, error=None)
                return _CACHE["catalogue"]
            raise RuntimeError("live catalogue returned no usable courses")
        except (urllib.error.URLError, RuntimeError, KeyError, ValueError, OSError) as exc:
            _CACHE.update(degraded=True, error=str(exc))

    _CACHE.update(catalogue=list(COURSES), fetched_at=now)
    return _CACHE["catalogue"]


def get_course(course_id):
    for c in catalogue():
        if c["id"] == course_id:
            return c
    return COURSE_BY_ID.get(course_id)


def enrol(user_ref: str, course_id: str) -> dict:
    """Enrol an official in a course. Returns {ok, remote, message}."""
    if mode() == "live":
        try:
            _request("/course/v1/enrol", {
                "request": {"courseId": course_id, "userId": user_ref}}, method="POST")
            return {"ok": True, "remote": True,
                    "message": "Enrolled on iGOT Karmayogi."}
        except Exception as exc:
            return {"ok": True, "remote": False,
                    "message": f"Recorded locally; iGOT enrolment deferred ({exc})."}
    return {"ok": True, "remote": False,
            "message": "Enrolment recorded (demo mode - not sent to iGOT)."}


def fetch_progress(user_ref: str) -> list:
    """Pull enrolment/completion status from iGOT for a user."""
    if mode() != "live":
        return []
    try:
        data = _request(f"/course/v1/user/enrolment/{user_ref}")
        rows = data.get("result", {}).get("courses", [])
        return [{
            "course_id": r.get("courseId"),
            "status": {2: "completed", 1: "in_progress"}.get(r.get("status"), "enrolled"),
            "progress": float(r.get("completionPercentage") or 0),
            "completed_on": r.get("completedOn"),
        } for r in rows if r.get("courseId")]
    except Exception as exc:
        _CACHE.update(degraded=True, error=str(exc))
        return []


def push_competency_scores(user_ref: str, scores: dict) -> bool:
    """Write updated competency levels back to the officer's iGOT Karmayogi profile."""
    if mode() != "live":
        return False
    try:
        _request("/user/v1/competency/update", {
            "request": {"userId": user_ref,
                        "competencies": [{"id": k, "level": v} for k, v in scores.items()]}},
            method="POST")
        return True
    except Exception as exc:
        _CACHE.update(degraded=True, error=str(exc))
        return False
