"""
Personalised learning-pathway recommender.

Two stages, deliberately separated:

STAGE 1 - SCORING (which courses are relevant at all?)
    A hybrid score per course:
      * competency coverage  - explicit mapping of course -> competency levels delivered,
                               scored against the learner's *prioritised* open gaps
      * semantic relevance   - cosine similarity in the shared LSA space between the
                               course text and a gap-weighted query, which catches
                               relevant courses whose competency tags are incomplete
      * level fit            - a Foundation course is wasted on a level-4 practitioner,
                               an Advanced one is wasted on a beginner
      * departmental priority- organisational steer
      * collaborative signal - what officials with a similar profile actually completed
      * quality              - catalogue rating
      * novelty              - already-completed courses are excluded, in-progress demoted

STAGE 2 - PATH CONSTRUCTION (which of them, in what order?)
    Greedy submodular selection against a *decaying residual gap vector*. After a course
    is added to the path, the gaps it closes are reduced, so the next pick is chosen for
    marginal gain per learning hour. This is what stops the system recommending four
    Python courses to the same person - the classic failure of naive similarity ranking.

    Selected courses are then sequenced Foundation -> Intermediate -> Advanced so the
    path is actually learnable in order.
"""

from __future__ import annotations

import math

from ..data.competencies import COMPETENCY_BY_ID
from ..data.courses import COURSE_BY_ID, COURSES, LEVEL_ORDER
from ..data.roles import DEPARTMENT_PRIORITIES
from .embeddings import get_index
from .gap import gap_vector_text

WEIGHTS = {
    "coverage": 0.46,
    "semantic": 0.16,
    "level_fit": 0.13,
    "dept": 0.09,
    "collaborative": 0.07,
    "quality": 0.05,
    "emerging": 0.04,
}


def _level_fit(course, gap_rows_by_id, learner_profile):
    """
    How well does the course's difficulty match where the learner actually is on the
    competencies it teaches? Returns 0..1.
    """
    fits = []
    for cid, delivered in course["competencies"].items():
        if cid not in learner_profile:
            continue
        current = learner_profile[cid]["level"]
        # Ideal course delivers roughly one to two levels above where you are.
        ideal = current + 1.25
        distance = abs(delivered - ideal)
        fits.append(math.exp(-0.55 * distance ** 2))
        # A course that teaches below your current level adds little.
        if delivered <= current - 0.5:
            fits[-1] *= 0.35
    return sum(fits) / len(fits) if fits else 0.35


def _collaborative_signal(course_id, peer_completions):
    """
    peer_completions: {course_id: count} aggregated over officials in the same
    role+department cohort. Log-damped so a runaway-popular course cannot dominate.
    """
    if not peer_completions:
        return 0.0
    n = peer_completions.get(course_id, 0)
    top = max(peer_completions.values()) or 1
    return math.log1p(n) / math.log1p(top)


def score_courses(analysis, learner_profile, official,
                  completed_ids=(), in_progress_ids=(), peer_completions=None,
                  index=None):
    """Stage 1. Returns a list of scored candidate dicts, best first."""
    index = index or get_index()
    completed = set(completed_ids)
    in_progress = set(in_progress_ids)
    peer_completions = peer_completions or {}

    gap_rows = {g["competency_id"]: g for g in analysis["gaps"]}
    max_priority = max((g["priority_score"] for g in analysis["gaps"]), default=1.0) or 1.0

    query = gap_vector_text(analysis)
    semantic = index.course_scores(query)
    sem_max = max(semantic.values()) or 1.0

    dept_priorities = set(DEPARTMENT_PRIORITIES.get(official.get("department"), []))

    results = []
    for course in COURSES:
        if course["id"] in completed:
            continue

        # ---- coverage --------------------------------------------------------
        coverage_raw = 0.0
        covered = []
        for cid, delivered in course["competencies"].items():
            row = gap_rows.get(cid)
            if not row or row["gap"] <= 0.25:
                continue
            # Value = how much of the open gap this course can actually close.
            closes = max(0.0, min(delivered, row["target_level"]) - row["current_level"])
            if closes <= 0:
                continue
            weight = row["priority_score"] / max_priority
            coverage_raw += closes * weight
            covered.append({
                "competency_id": cid,
                "competency": COMPETENCY_BY_ID[cid]["name"],
                "closes": round(closes, 2),
                "gap": row["gap"],
                "severity": row["severity"],
            })
        coverage = 1 - math.exp(-1.05 * coverage_raw)   # saturating, 0..1

        # ---- semantic --------------------------------------------------------
        sem = max(0.0, semantic.get(course["id"], 0.0)) / sem_max

        # ---- level fit -------------------------------------------------------
        fit = _level_fit(course, gap_rows, learner_profile)

        # ---- departmental priority ------------------------------------------
        dept = 0.0
        if dept_priorities:
            hits = sum(1 for cid in course["competencies"] if cid in dept_priorities)
            dept = min(1.0, hits / 2.0)

        # ---- collaborative ---------------------------------------------------
        collab = _collaborative_signal(course["id"], peer_completions)

        # ---- quality ---------------------------------------------------------
        quality = (course["rating"] - 3.5) / 1.5
        quality = min(1.0, max(0.0, quality))

        # ---- emerging tech ---------------------------------------------------
        emerging = min(1.0, sum(
            1 for cid in course["competencies"]
            if COMPETENCY_BY_ID.get(cid, {}).get("emerging")
        ) / 2.0)

        total = (WEIGHTS["coverage"] * coverage + WEIGHTS["semantic"] * sem
                 + WEIGHTS["level_fit"] * fit + WEIGHTS["dept"] * dept
                 + WEIGHTS["collaborative"] * collab + WEIGHTS["quality"] * quality
                 + WEIGHTS["emerging"] * emerging)

        if course["id"] in in_progress:
            total *= 0.6

        results.append({
            "course_id": course["id"],
            "course": course,
            "score": round(total, 4),
            "match_percent": round(min(99.0, total * 118), 1),
            "covers": sorted(covered, key=lambda c: -c["closes"]),
            "components": {
                "coverage": round(coverage, 3),
                "semantic": round(sem, 3),
                "level_fit": round(fit, 3),
                "department_priority": round(dept, 3),
                "collaborative": round(collab, 3),
                "quality": round(quality, 3),
                "emerging": round(emerging, 3),
            },
            "in_progress": course["id"] in in_progress,
            "reason": _explain(course, covered, sem, dept, collab, fit),
        })

    results.sort(key=lambda r: -r["score"])
    return results


def _explain(course, covered, sem, dept, collab, fit):
    """Human-readable justification - required for trust in a government system."""
    bits = []
    if covered:
        top = covered[0]
        names = ", ".join(c["competency"] for c in covered[:2])
        bits.append(f"closes your {top['severity']} gap in {names}")
    if dept >= 0.5:
        bits.append("aligned to your division's stated priorities")
    if fit >= 0.6:
        bits.append(f"pitched at the right level ({course['level']})")
    if collab >= 0.5:
        bits.append("widely completed by officers in your role and department")
    if not bits and sem > 0.5:
        bits.append("semantically close to your development needs")
    if not bits:
        bits.append("broadens your competency base")
    return "Recommended because it " + "; ".join(bits) + "."


# ---------------------------------------------------------------------------------
#  Stage 2 - learning path construction
# ---------------------------------------------------------------------------------

def build_learning_path(analysis, learner_profile, scored, max_hours=140, max_courses=8,
                        decay=0.55):
    """
    Greedy marginal-gain selection over a residual gap vector.

    `decay` controls how much of a gap is considered still-open after a course has been
    added to the path (0.55 = a course is assumed to close ~45% of the modelled gap in
    practice, which keeps a second course on the same competency possible but demoted).
    """
    residual = {g["competency_id"]: g["gap"] for g in analysis["gaps"]}
    priority = {g["competency_id"]: g["priority_score"] for g in analysis["gaps"]}
    max_priority = max(priority.values(), default=1.0) or 1.0

    by_id = {s["course_id"]: s for s in scored}
    remaining = {s["course_id"] for s in scored if not s["in_progress"]}

    selected = []
    hours = 0.0

    while remaining and len(selected) < max_courses and hours < max_hours:
        best, best_gain = None, 0.0
        for cid in remaining:
            cand = by_id[cid]
            course = cand["course"]
            if hours + course["duration_hours"] > max_hours * 1.35:
                continue
            gain = 0.0
            for comp_id, delivered in course["competencies"].items():
                r = residual.get(comp_id, 0.0)
                if r <= 0.1:
                    continue
                current = learner_profile[comp_id]["level"] if comp_id in learner_profile else 0
                closes = max(0.0, min(delivered - current, r))
                gain += closes * (priority.get(comp_id, 0) / max_priority)
            # Blend marginal gap-closing with the overall relevance score, then
            # normalise by effort so a 120-hour programme must earn its place.
            value = (0.75 * gain + 0.25 * cand["score"] * 2.0)
            efficiency = value / math.sqrt(max(course["duration_hours"], 4))
            if efficiency > best_gain:
                best_gain, best = efficiency, cand

        if best is None:
            break

        course = best["course"]
        uplift = {}
        for comp_id, delivered in course["competencies"].items():
            if comp_id not in residual:
                continue
            current = learner_profile[comp_id]["level"] if comp_id in learner_profile else 0
            closes = max(0.0, min(delivered - current, residual[comp_id]))
            if closes > 0:
                uplift[comp_id] = round(closes * (1 - decay) + closes * decay * 0.0, 2)
                residual[comp_id] = round(residual[comp_id] * decay, 3)

        selected.append({**best, "expected_uplift": uplift, "marginal_value": round(best_gain, 3)})
        hours += course["duration_hours"]
        remaining.discard(course["id"])

    # ---- sequence into stages ------------------------------------------------
    selected.sort(key=lambda s: (LEVEL_ORDER.get(s["course"]["level"], 2), -s["score"]))
    stages = {"Foundation": [], "Intermediate": [], "Advanced": []}
    for i, item in enumerate(selected, start=1):
        item["sequence"] = i
        stages.setdefault(item["course"]["level"], []).append(item)

    projected = _project_readiness(analysis, selected)

    return {
        "courses": selected,
        "stages": [
            {"stage": name, "items": stages.get(name, [])}
            for name in ["Foundation", "Intermediate", "Advanced"] if stages.get(name)
        ],
        "total_hours": int(sum(s["course"]["duration_hours"] for s in selected)),
        "course_count": len(selected),
        "igot_count": sum(1 for s in selected if s["course"]["source"] == "igot"),
        "tpac_count": sum(1 for s in selected if s["course"]["source"] == "nssta_tpac"),
        "current_readiness": analysis["role_readiness"],
        "projected_readiness": projected,
        "readiness_uplift": round(projected - analysis["role_readiness"], 1),
        "estimated_weeks": max(1, int(round(sum(
            s["course"]["duration_hours"] for s in selected) / 6.0))),
    }


def _project_readiness(analysis, selected):
    """Recompute role readiness assuming every course in the path is completed."""
    gains = {}
    for item in selected:
        for cid, delivered in item["course"]["competencies"].items():
            gains[cid] = max(gains.get(cid, 0.0), delivered)

    num = den = 0.0
    for g in analysis["gaps"]:
        cid, tgt, w = g["competency_id"], g["target_level"], g["criticality"]
        if tgt <= 0:
            continue
        projected_level = max(g["current_level"], min(gains.get(cid, 0.0), tgt))
        # Assume 85% of the modelled uplift is actually realised.
        realised = g["current_level"] + 0.85 * (projected_level - g["current_level"])
        num += w * min(realised, tgt)
        den += w * tgt
    return round(100.0 * num / den, 1) if den else 0.0


def search(query, top_k=12, index=None):
    """Free-text semantic search over the catalogue (powers the course explorer)."""
    index = index or get_index()
    ranked = index.search_courses(query, top_k=top_k)
    out = []
    for cid, sim in ranked:
        if sim <= 0.02:
            continue
        course = COURSE_BY_ID[cid]
        out.append({"course": course, "similarity": round(float(sim), 3)})
    return out
