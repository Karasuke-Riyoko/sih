"""
Automated skill-gap analysis.

Compares an official's inferred competency profile against:
  1. the target profile of their **current role**  -> role readiness
  2. the target profile of the **next role** in the career ladder -> promotion readiness
  3. **departmental strategic priorities** -> organisational alignment

and produces a prioritised, explainable gap list. Priority is not just the raw gap: a
1-level shortfall on a mission-critical competency outranks a 2-level shortfall on a
peripheral one, and a competency the department has flagged as a strategic priority is
pulled up the list. That ordering is what the learning-path sequencer consumes.
"""

from __future__ import annotations

from ..data.competencies import COMPETENCY_BY_ID, DOMAINS, EMERGING_COMPETENCIES
from ..data.roles import (DEPARTMENT_PRIORITIES, ROLE_BY_ID, criticality,
                          next_role_ids, target_profile)

SEVERITY_ORDER = ["critical", "high", "moderate", "minor", "met"]


def _severity(gap: float, crit: float) -> str:
    if gap <= 0.25:
        return "met"
    if crit >= 2.0:
        if gap >= 1.5:
            return "critical"
        if gap >= 0.75:
            return "high"
        return "moderate"
    if gap >= 2.0:
        return "high"
    if gap >= 1.0:
        return "moderate"
    return "minor"


def analyse(profile: dict, official: dict) -> dict:
    """
    profile: output of CompetencyProfiler.build
    official: needs role_id, department
    """
    role_id = official.get("role_id")
    department = official.get("department")
    role = ROLE_BY_ID.get(role_id, {})
    targets = target_profile(role_id)

    priorities = set(DEPARTMENT_PRIORITIES.get(department, []))

    # Target profile of the next role on the ladder (union of maxima if several).
    nxt_ids = next_role_ids(role_id)
    next_targets = {}
    for nid in nxt_ids:
        for cid, lvl in target_profile(nid).items():
            next_targets[cid] = max(next_targets.get(cid, 0), lvl)

    gaps = []
    for cid, target in targets.items():
        comp = COMPETENCY_BY_ID[cid]
        current = profile[cid]["level"]
        crit = criticality(role_id, cid)
        gap = max(0.0, target - current)

        future_target = next_targets.get(cid, target)
        future_gap = max(0.0, future_target - current)

        # ---- priority score -------------------------------------------------
        # Base: how far short, weighted by how critical the competency is to the role.
        score = gap * crit * 18.0
        # A department priority is an organisational signal, not a personal one.
        if cid in priorities:
            score += 12.0
        # Emerging technology competencies are weighted up: the whole point of the
        # capacity-building mandate is to close these before they become critical.
        if cid in EMERGING_COMPETENCIES:
            score += 8.0
        # Promotion readiness contributes, at lower weight than the current role.
        score += max(0.0, future_gap - gap) * 6.0
        # Low-confidence estimates are nudged up: if we do not know, we should assess.
        score += (1.0 - profile[cid]["confidence"]) * 5.0

        gaps.append({
            "competency_id": cid,
            "competency": comp["name"],
            "domain": comp["domain"],
            "domain_name": DOMAINS[comp["domain"]]["name"],
            "current_level": round(current, 2),
            "target_level": target,
            "future_target_level": future_target,
            "gap": round(gap, 2),
            "future_gap": round(future_gap, 2),
            "criticality": crit,
            "is_critical_for_role": crit >= 2.0,
            "is_department_priority": cid in priorities,
            "is_emerging": cid in EMERGING_COMPETENCIES,
            "confidence": profile[cid]["confidence"],
            "severity": _severity(gap, crit),
            "priority_score": round(score, 1),
            "evidence": profile[cid]["evidence"][-3:],
        })

    gaps.sort(key=lambda g: (-g["priority_score"], -g["gap"]))

    # ---- readiness -----------------------------------------------------------
    def readiness(target_map):
        num = den = 0.0
        for cid, tgt in target_map.items():
            if tgt <= 0:
                continue
            w = criticality(role_id, cid)
            num += w * min(profile[cid]["level"], tgt)
            den += w * tgt
        return round(100.0 * num / den, 1) if den else 0.0

    role_readiness = readiness(targets)
    promo_readiness = readiness(next_targets) if next_targets else None

    domain_gaps = {}
    for dom in DOMAINS:
        rows = [g for g in gaps if g["domain"] == dom]
        domain_gaps[dom] = {
            "name": DOMAINS[dom]["name"],
            "short": DOMAINS[dom]["short"],
            "colour": DOMAINS[dom]["colour"],
            "avg_current": round(sum(r["current_level"] for r in rows) / len(rows), 2) if rows else 0,
            "avg_target": round(sum(r["target_level"] for r in rows) / len(rows), 2) if rows else 0,
            "total_gap": round(sum(r["gap"] for r in rows), 2),
            "open_gaps": sum(1 for r in rows if r["gap"] > 0.25),
        }

    counts = {s: sum(1 for g in gaps if g["severity"] == s) for s in SEVERITY_ORDER}

    return {
        "role_id": role_id,
        "role_name": role.get("name"),
        "next_roles": [{"id": r, "name": ROLE_BY_ID[r]["name"]} for r in nxt_ids if r in ROLE_BY_ID],
        "department": department,
        "role_readiness": role_readiness,
        "promotion_readiness": promo_readiness,
        "severity_counts": counts,
        "domain_gaps": domain_gaps,
        "gaps": gaps,
        "top_gaps": [g for g in gaps if g["gap"] > 0.25][:10],
        "strengths": sorted(
            [g for g in gaps if g["current_level"] >= max(3.0, g["target_level"])],
            key=lambda g: -g["current_level"],
        )[:6],
    }


def gap_vector_text(analysis: dict, top_n: int = 8) -> str:
    """
    Build a single text query describing what this official needs to learn.
    Used as the semantic query against the course catalogue.
    """
    parts = []
    for g in analysis["gaps"][:top_n]:
        if g["gap"] <= 0.25:
            continue
        comp = COMPETENCY_BY_ID[g["competency_id"]]
        weight = max(1, int(round(g["gap"] * g["criticality"])))
        # Repeat proportional to need: crude but effective term weighting for TF-IDF.
        parts.extend([f"{comp['name']} {comp['keywords']}"] * weight)
    return " ".join(parts) if parts else "professional development official statistics"
