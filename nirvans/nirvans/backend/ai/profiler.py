"""
Automatic competency profiling.

Builds a full competency profile for an official from the information the problem
statement says is available - designation, department, job role, current assignment,
educational qualifications, work experience and previous trainings - and fuses it with
any objective evidence the platform has collected (assessment scores).

Every inferred level carries a *confidence* and an *evidence trail*, because a competency
score that an officer cannot interrogate is a score no officer will trust. This is the
explainability layer of the AI engine.

Evidence sources, in increasing order of trust:

    tenure inference  <  self-assessment  <  qualification  <  training completed  <  assessment
"""

from __future__ import annotations

import datetime as _dt
import math

from ..data.competencies import COMPETENCIES, COMPETENCY_BY_ID
from ..data.courses import COURSE_BY_ID
from ..data.roles import ROLE_BY_ID, target_profile
from .embeddings import get_index

CURRENT_YEAR = _dt.date.today().year

# How much of the role target a person is assumed to have absorbed purely by serving in
# the role. Saturating curve: fast in the first three years, flattening after ~8.
def _tenure_factor(years_in_role: float) -> float:
    return 0.30 + 0.52 * (1 - math.exp(-0.35 * max(years_in_role, 0)))


# Not every competency is absorbed by doing the job. An officer genuinely picks up survey
# methodology by running surveys, and picks up communication by writing notes - but nobody
# learns cloud architecture or machine learning by sitting in the chair for another year.
# Modelling that asymmetry is what makes the emerging-technology gaps show up honestly
# instead of being papered over by seniority.
_ABSORBABLE_BY_TENURE = {
    "statistical": 1.00,
    "behavioural": 0.95,
    "governance": 0.80,
    "technical": 0.66,
}
_EMERGING_ABSORPTION = 0.45   # applied on top, for emerging-technology competencies


# Weight of a completed training, decayed by how long ago it was (skills go stale, and
# technical skills go stale faster than statistical or behavioural ones).
_DECAY_HALFLIFE = {"technical": 4.0, "governance": 5.0, "statistical": 8.0, "behavioural": 10.0}


def _recency_weight(year: int | None, domain: str) -> float:
    if not year:
        return 0.6
    age = max(CURRENT_YEAR - int(year), 0)
    half = _DECAY_HALFLIFE.get(domain, 6.0)
    return max(0.45, 0.5 ** (age / half))


_QUALIFICATION_WEIGHT = {
    "phd": 1.0, "doctorate": 1.0,
    "m.stat": 0.92, "mstat": 0.92, "m.sc": 0.85, "msc": 0.85, "m.a": 0.78, "ma": 0.78,
    "m.tech": 0.88, "mtech": 0.88, "m.e": 0.86, "mba": 0.72, "pgdm": 0.7,
    "b.stat": 0.7, "bstat": 0.7, "b.sc": 0.6, "bsc": 0.6, "b.tech": 0.65, "btech": 0.65,
    "b.a": 0.52, "ba": 0.52, "b.com": 0.5, "bcom": 0.5, "diploma": 0.45,
}


def _qualification_strength(qualification: str) -> float:
    q = (qualification or "").lower()
    best = 0.5
    for token, weight in _QUALIFICATION_WEIGHT.items():
        if token in q:
            best = max(best, weight)
    return best


class CompetencyProfiler:
    """Fuses every available signal into a defensible current-competency estimate."""

    def __init__(self, index=None):
        self.index = index or get_index()

    # ------------------------------------------------------------------ main entry
    def build(self, official: dict) -> dict:
        """
        `official` keys used:
            role_id, department, years_experience, years_in_role, qualification,
            specialisation, current_assignment, trainings [{course_id|title, year}],
            self_assessment {comp_id: level}, assessment_scores {comp_id: 0-100}
        Returns {comp_id: {level, confidence, evidence[]}}
        """
        role_id = official.get("role_id")
        targets = target_profile(role_id)
        role = ROLE_BY_ID.get(role_id, {})

        profile = {
            c["id"]: {"level": 0.0, "confidence": 0.25, "evidence": []}
            for c in COMPETENCIES
        }

        self._apply_tenure(profile, official, targets, role)
        self._apply_qualification(profile, official)
        self._apply_assignment(profile, official)
        self._apply_trainings(profile, official)
        self._apply_self_assessment(profile, official)
        self._apply_assessments(profile, official)

        for cid, entry in profile.items():
            entry["level"] = round(min(5.0, max(0.0, entry["level"])), 2)
            entry["confidence"] = round(min(0.98, max(0.2, entry["confidence"])), 2)
            entry["band"] = int(math.floor(entry["level"] + 0.5))
        return profile

    # ------------------------------------------------------------------- signal 1
    def _apply_tenure(self, profile, official, targets, role):
        yrs_role = float(official.get("years_in_role") or 0)
        yrs_total = float(official.get("years_experience") or 0)
        factor = _tenure_factor(yrs_role)
        # Total service adds a small general uplift beyond the current posting.
        general = min(0.35, 0.03 * yrs_total)
        role_name = role.get("name", "current role")
        for cid, target in targets.items():
            comp = COMPETENCY_BY_ID[cid]
            absorb = _ABSORBABLE_BY_TENURE.get(comp["domain"], 0.8)
            if comp.get("emerging"):
                absorb *= _EMERGING_ABSORPTION
            level = target * factor * absorb + general * absorb
            profile[cid]["level"] = level
            profile[cid]["confidence"] = 0.3
            if level >= 1.0:
                profile[cid]["evidence"].append({
                    "source": "tenure",
                    "weight": "low",
                    "text": f"{yrs_role:.0f} yr in {role_name} "
                            f"(role expects level {target}); "
                            f"{int(absorb * 100)}% of this competency is absorbable on the job "
                            f"→ inferred {level:.1f}",
                })

    # ------------------------------------------------------------------- signal 2
    def _apply_qualification(self, profile, official):
        qual = official.get("qualification") or ""
        spec = official.get("specialisation") or ""
        if not (qual or spec):
            return
        strength = _qualification_strength(qual)
        text = f"{qual} {spec}"
        scores = self.index.competency_scores(text)
        top = sorted(scores.items(), key=lambda kv: -kv[1])[:8]
        for cid, sim in top:
            if sim <= 0.08:
                continue
            boost = 5.0 * strength * min(sim * 1.6, 0.62)
            if boost > profile[cid]["level"]:
                profile[cid]["level"] = boost
                profile[cid]["confidence"] = max(profile[cid]["confidence"], 0.45)
                profile[cid]["evidence"].append({
                    "source": "qualification",
                    "weight": "medium",
                    "text": f"Qualification '{text.strip()}' semantically matches "
                            f"this competency (similarity {sim:.2f})",
                })

    # ------------------------------------------------------------------- signal 3
    def _apply_assignment(self, profile, official):
        assignment = official.get("current_assignment") or ""
        if len(assignment.strip()) < 12:
            return
        scores = self.index.competency_scores(assignment)
        top = sorted(scores.items(), key=lambda kv: -kv[1])[:6]
        for cid, sim in top:
            if sim <= 0.10:
                continue
            uplift = min(0.9, sim * 2.2)
            profile[cid]["level"] += uplift
            profile[cid]["confidence"] = max(profile[cid]["confidence"], 0.5)
            profile[cid]["evidence"].append({
                "source": "assignment",
                "weight": "medium",
                "text": f"Current assignment involves this competency "
                        f"(semantic similarity {sim:.2f}, +{uplift:.1f})",
            })

    # ------------------------------------------------------------------- signal 4
    def _apply_trainings(self, profile, official):
        for tr in official.get("trainings") or []:
            course = COURSE_BY_ID.get(tr.get("course_id"))
            year = tr.get("year")
            if course:
                title = course["title"]
                delivered = course["competencies"]
            else:
                # Free-text training record (e.g. legacy record with no course id):
                # infer what it taught semantically.
                title = tr.get("title") or ""
                if len(title.strip()) < 6:
                    continue
                scores = self.index.competency_scores(title + " " + (tr.get("notes") or ""))
                top = sorted(scores.items(), key=lambda kv: -kv[1])[:3]
                delivered = {cid: 3 for cid, sim in top if sim > 0.15}
            for cid, lvl in delivered.items():
                if cid not in profile:
                    continue
                domain = COMPETENCY_BY_ID[cid]["domain"]
                w = _recency_weight(year, domain)
                attained = lvl * (0.55 + 0.45 * w)
                if attained > profile[cid]["level"]:
                    profile[cid]["level"] = attained
                profile[cid]["confidence"] = max(profile[cid]["confidence"], 0.7 * w + 0.2)
                profile[cid]["evidence"].append({
                    "source": "training",
                    "weight": "high",
                    "text": f"Completed '{title}'"
                            + (f" in {year}" if year else "")
                            + f" → delivers level {lvl} (recency weight {w:.2f})",
                })

    # ------------------------------------------------------------------- signal 5
    def _apply_self_assessment(self, profile, official):
        sa = official.get("self_assessment") or {}
        for cid, lvl in sa.items():
            if cid not in profile:
                continue
            try:
                lvl = float(lvl)
            except (TypeError, ValueError):
                continue
            # Self-reports are optimistic; blend rather than replace, and shrink toward
            # the inferred value.
            blended = 0.62 * profile[cid]["level"] + 0.38 * lvl
            profile[cid]["level"] = blended
            profile[cid]["confidence"] = max(profile[cid]["confidence"], 0.55)
            profile[cid]["evidence"].append({
                "source": "self-assessment",
                "weight": "medium",
                "text": f"Self-rated {lvl:.0f}; blended with inferred evidence → {blended:.1f}",
            })

    # ------------------------------------------------------------------- signal 6
    def _apply_assessments(self, profile, official):
        """Objective platform assessments dominate every other signal."""
        for cid, score in (official.get("assessment_scores") or {}).items():
            if cid not in profile:
                continue
            try:
                score = float(score)
            except (TypeError, ValueError):
                continue
            measured = round(5.0 * (score / 100.0), 2)
            prior = profile[cid]["level"]
            fused = 0.75 * measured + 0.25 * prior
            profile[cid]["level"] = fused
            profile[cid]["confidence"] = 0.95
            profile[cid]["evidence"].append({
                "source": "assessment",
                "weight": "very high",
                "text": f"Platform assessment scored {score:.0f}% → measured level "
                        f"{measured:.1f} (fused with prior evidence → {fused:.1f})",
            })


def domain_summary(profile: dict) -> dict:
    """Average attained level per domain - drives the radar chart."""
    from ..data.competencies import DOMAINS
    out = {}
    for dom in DOMAINS:
        vals = [profile[c["id"]]["level"] for c in COMPETENCIES if c["domain"] == dom]
        out[dom] = round(sum(vals) / len(vals), 2) if vals else 0.0
    return out


def overall_score(profile: dict) -> float:
    vals = [v["level"] for v in profile.values()]
    return round(sum(vals) / len(vals), 2) if vals else 0.0
