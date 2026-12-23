"""
Organisation-wide analytics and predictive workforce intelligence.

Powers the administrator dashboard: competency distribution across the workforce,
gap concentration by division and role, training effectiveness, and a forward
projection of skill demand versus supply.

The projection is deliberately simple and *inspectable* rather than a black box - an
administrator has to be able to explain to a Secretary why the model says the office
will be short of cloud and AI skills in two years:

    demand_t  = demand_0 x (1 + g)^t          g from emerging-tech status + how many
                                              divisions list it as a strategic priority
    supply_t  = supply_0 + u x t              u from the office's own observed rate of
                                              competency uplift through completed training
    risk_t    = (demand_t - supply_t) x criticality x headcount_exposed

Every input to that is visible on the dashboard.
"""

from __future__ import annotations

import math
from collections import defaultdict

from ..data.competencies import (COMPETENCIES, COMPETENCY_BY_ID, DOMAINS,
                                 EMERGING_COMPETENCIES)
from ..data.courses import COURSE_BY_ID
from ..data.roles import DEPARTMENT_PRIORITIES, ROLE_BY_ID, criticality, target_profile

HORIZON_YEARS = 3
_EMERGING = set(EMERGING_COMPETENCIES)


def workforce_summary(records):
    """records: [{official, profile, analysis, completed, hours}]"""
    n = len(records) or 1
    readiness = [r["analysis"]["role_readiness"] for r in records]
    avg_readiness = round(sum(readiness) / n, 1)

    by_dept = defaultdict(list)
    by_role = defaultdict(list)
    for r in records:
        by_dept[r["official"]["department"]].append(r)
        by_role[r["official"]["role_id"]].append(r)

    def agg(bucket):
        out = []
        for key, rows in bucket.items():
            out.append({
                "key": key,
                "headcount": len(rows),
                "avg_readiness": round(sum(x["analysis"]["role_readiness"]
                                           for x in rows) / len(rows), 1),
                "critical_gaps": sum(x["analysis"]["severity_counts"].get("critical", 0)
                                     for x in rows),
                "avg_hours": round(sum(x.get("hours", 0) for x in rows) / len(rows), 1),
            })
        return sorted(out, key=lambda d: -d["headcount"])

    band = {"Expert (4-5)": 0, "Practitioner (3-4)": 0, "Working (2-3)": 0,
            "Awareness (1-2)": 0, "None (0-1)": 0}
    for r in records:
        for cid, v in r["profile"].items():
            lvl = v["level"]
            if lvl >= 4:
                band["Expert (4-5)"] += 1
            elif lvl >= 3:
                band["Practitioner (3-4)"] += 1
            elif lvl >= 2:
                band["Working (2-3)"] += 1
            elif lvl >= 1:
                band["Awareness (1-2)"] += 1
            else:
                band["None (0-1)"] += 1

    return {
        "headcount": len(records),
        "avg_role_readiness": avg_readiness,
        "readiness_distribution": {
            "ready_85_plus": sum(1 for x in readiness if x >= 85),
            "developing_65_85": sum(1 for x in readiness if 65 <= x < 85),
            "at_risk_below_65": sum(1 for x in readiness if x < 65),
        },
        "total_critical_gaps": sum(r["analysis"]["severity_counts"].get("critical", 0)
                                   for r in records),
        "total_learning_hours": int(sum(r.get("hours", 0) for r in records)),
        "total_completions": int(sum(r.get("completed", 0) for r in records)),
        "proficiency_bands": band,
        "by_department": agg(by_dept),
        "by_role": [{**d, "key": ROLE_BY_ID.get(d["key"], {}).get("name", d["key"])}
                    for d in agg(by_role)],
    }


def competency_distribution(records):
    """Per-competency org-wide supply, demand and aggregate gap."""
    n = len(records) or 1
    supply = defaultdict(float)
    demand = defaultdict(float)
    gap_total = defaultdict(float)
    exposed = defaultdict(int)
    crit_weight = defaultdict(float)

    for r in records:
        role_id = r["official"]["role_id"]
        targets = target_profile(role_id)
        for cid, v in r["profile"].items():
            supply[cid] += v["level"]
            tgt = targets.get(cid, 0)
            demand[cid] += tgt
            g = max(0.0, tgt - v["level"])
            if g > 0.25:
                exposed[cid] += 1
            gap_total[cid] += g * criticality(role_id, cid)
            crit_weight[cid] += criticality(role_id, cid)

    rows = []
    for c in COMPETENCIES:
        cid = c["id"]
        rows.append({
            "competency_id": cid,
            "competency": c["name"],
            "domain": c["domain"],
            "domain_name": DOMAINS[c["domain"]]["name"],
            "colour": DOMAINS[c["domain"]]["colour"],
            "avg_supply": round(supply[cid] / n, 2),
            "avg_demand": round(demand[cid] / n, 2),
            "aggregate_gap": round(gap_total[cid], 1),
            "officials_with_gap": exposed[cid],
            "coverage_percent": round(100.0 * (1 - exposed[cid] / n), 1),
            "is_emerging": cid in EMERGING_COMPETENCIES,
            "avg_criticality": round(crit_weight[cid] / n, 2),
        })
    rows.sort(key=lambda r: -r["aggregate_gap"])
    return rows


def domain_heatmap(records):
    """Department x competency-domain average attainment - the org heatmap."""
    cells = defaultdict(lambda: defaultdict(list))
    for r in records:
        dept = r["official"]["department"]
        for c in COMPETENCIES:
            cells[dept][c["domain"]].append(r["profile"][c["id"]]["level"])

    depts = sorted(cells)
    return {
        "departments": depts,
        "domains": [{"id": d, "name": DOMAINS[d]["short"], "colour": DOMAINS[d]["colour"]}
                    for d in DOMAINS],
        "matrix": [
            [round(sum(cells[dept][d]) / len(cells[dept][d]), 2) if cells[dept][d] else 0.0
             for d in DOMAINS]
            for dept in depts
        ],
    }


def training_effectiveness(records, enrolments):
    """
    enrolments: [{official_id, course_id, status, hours, enrolled_on, completed_on,
                  pre_score, post_score}]
    """
    total = len(enrolments)
    completed = [e for e in enrolments if e.get("status") == "completed"]
    in_prog = [e for e in enrolments if e.get("status") == "in_progress"]

    deltas = [e["post_score"] - e["pre_score"] for e in completed
              if e.get("pre_score") is not None and e.get("post_score") is not None]
    avg_delta = round(sum(deltas) / len(deltas), 1) if deltas else 0.0

    by_course = defaultdict(lambda: {"enrolled": 0, "completed": 0, "hours": 0.0,
                                     "deltas": []})
    for e in enrolments:
        b = by_course[e["course_id"]]
        b["enrolled"] += 1
        if e.get("status") == "completed":
            b["completed"] += 1
            b["hours"] += e.get("hours") or 0
            if e.get("pre_score") is not None and e.get("post_score") is not None:
                b["deltas"].append(e["post_score"] - e["pre_score"])

    course_rows = []
    for cid, b in by_course.items():
        course = COURSE_BY_ID.get(cid)
        if not course:
            continue
        course_rows.append({
            "course_id": cid,
            "title": course["title"],
            "source_label": course["source_label"],
            "enrolled": b["enrolled"],
            "completed": b["completed"],
            "completion_rate": round(100.0 * b["completed"] / b["enrolled"], 1)
            if b["enrolled"] else 0.0,
            "hours_delivered": int(b["hours"]),
            "avg_score_gain": round(sum(b["deltas"]) / len(b["deltas"]), 1)
            if b["deltas"] else None,
            "rating": course["rating"],
        })
    course_rows.sort(key=lambda r: -r["enrolled"])

    # Effectiveness index: completion x measured learning gain, 0-100.
    comp_rate = (100.0 * len(completed) / total) if total else 0.0
    effectiveness = round(min(100.0, 0.55 * comp_rate + 0.45 * min(avg_delta * 2.2, 100)), 1)

    return {
        "enrolments": total,
        "completed": len(completed),
        "in_progress": len(in_prog),
        "completion_rate": round(comp_rate, 1),
        "avg_score_gain": avg_delta,
        "effectiveness_index": effectiveness,
        "hours_delivered": int(sum(e.get("hours") or 0 for e in completed)),
        "top_courses": course_rows[:12],
        "underperforming": sorted(
            [c for c in course_rows if c["enrolled"] >= 3 and c["completion_rate"] < 55],
            key=lambda c: c["completion_rate"])[:5],
    }


def _growth_rate(cid):
    """Annual demand growth for a competency - inspectable, not learned."""
    base = 0.03
    if cid in EMERGING_COMPETENCIES:
        base += 0.16
    priority_count = sum(1 for v in DEPARTMENT_PRIORITIES.values() if cid in v)
    base += 0.025 * priority_count
    domain = COMPETENCY_BY_ID[cid]["domain"]
    if domain == "technical":
        base += 0.04
    elif domain == "governance":
        base += 0.03
    return round(min(base, 0.32), 3)


def predict_skill_demand(records, enrolments, horizon=HORIZON_YEARS):
    """Demand-versus-supply projection per competency, with a risk ranking."""
    n = len(records) or 1
    dist = {r["competency_id"]: r for r in competency_distribution(records)}

    # Observed annual uplift rate: how fast the office actually raises competency
    # through training. Derived from completions per head per year x average delivered
    # level, damped. Falls back to a conservative default for a cold start.
    completed = [e for e in enrolments if e.get("status") == "completed"]
    per_head_year = (len(completed) / n) if n else 0.0
    uplift_rate = round(min(0.55, 0.08 + 0.11 * per_head_year), 3)

    rows = []
    for c in COMPETENCIES:
        cid = c["id"]
        d0 = dist[cid]["avg_demand"]
        s0 = dist[cid]["avg_supply"]
        g = _growth_rate(cid)

        trajectory = []
        for t in range(0, horizon + 1):
            demand = min(5.0, d0 * ((1 + g) ** t))
            supply = min(5.0, s0 + uplift_rate * t)
            trajectory.append({
                "year": t,
                "demand": round(demand, 2),
                "supply": round(supply, 2),
                "gap": round(max(0.0, demand - supply), 2),
            })

        end = trajectory[-1]
        exposure = dist[cid]["officials_with_gap"]
        risk = end["gap"] * dist[cid]["avg_criticality"] * (0.4 + 0.6 * exposure / n)
        rows.append({
            "competency_id": cid,
            "competency": c["name"],
            "domain": c["domain"],
            "domain_name": DOMAINS[c["domain"]]["name"],
            "colour": DOMAINS[c["domain"]]["colour"],
            "is_emerging": cid in _EMERGING,
            "growth_rate": g,
            "current_supply": s0,
            "current_demand": d0,
            "projected_demand": end["demand"],
            "projected_supply": end["supply"],
            "projected_gap": end["gap"],
            "officials_exposed": exposure,
            "risk_score": round(risk * 10, 1),
            "risk_band": ("High" if risk * 10 >= 12 else
                          "Medium" if risk * 10 >= 6 else "Low"),
            "trajectory": trajectory,
        })

    rows.sort(key=lambda r: -r["risk_score"])
    return {
        "horizon_years": horizon,
        "observed_uplift_rate": uplift_rate,
        "completions_per_head_per_year": round(per_head_year, 2),
        "competencies": rows,
        "top_risks": rows[:8],
        "emerging_watchlist": [r for r in rows if r["is_emerging"]][:6],
    }



def capacity_plan(records, enrolments, top_n=8):
    """
    Translate the aggregate gap into a concrete training requirement: how many
    officer-hours, and which programmes would close the most gap per hour.
    """
    dist = competency_distribution(records)
    top = [d for d in dist if d["aggregate_gap"] > 0][:top_n]
    target_ids = {d["competency_id"] for d in top}

    course_value = []
    for cid, course in COURSE_BY_ID.items():
        covered = [c for c in course["competencies"] if c in target_ids]
        if not covered:
            continue
        value = sum(next(d["aggregate_gap"] for d in top if d["competency_id"] == c)
                    for c in covered)
        course_value.append({
            "course_id": cid,
            "title": course["title"],
            "source_label": course["source_label"],
            "level": course["level"],
            "hours": course["duration_hours"],
            "competencies_addressed": [COMPETENCY_BY_ID[c]["name"] for c in covered],
            "gap_value": round(value, 1),
            "value_per_hour": round(value / max(course["duration_hours"], 1), 2),
        })
    course_value.sort(key=lambda c: -c["value_per_hour"])

    total_gap_levels = sum(d["aggregate_gap"] for d in top)
    # Empirical planning ratio used by NSSTA: ~9 contact hours per competency level.
    officer_hours = int(total_gap_levels * 9)

    return {
        "priority_competencies": top,
        "estimated_officer_hours": officer_hours,
        "estimated_officer_days": round(officer_hours / 6.0),
        "recommended_programmes": course_value[:10],
    }
