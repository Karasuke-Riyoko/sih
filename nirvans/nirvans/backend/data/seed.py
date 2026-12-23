"""
Synthetic workforce for demonstration.

Generates a plausible statistical-office workforce - roles, tenures, qualifications,
training histories and enrolment records - so the administrator dashboard has real
distributions to analyse rather than an empty database. Deterministic (fixed seed) so
the demo shows the same numbers every time it is reset.

    python -m backend.data.seed [--officials 72] [--reset]
"""

from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta, timezone

from .. import db
from .competencies import COMPETENCIES
from .courses import COURSES
from .roles import DEPARTMENTS, ROLES

FIRST = ["Aarav", "Aditi", "Ananya", "Arjun", "Bhavya", "Chetan", "Deepika", "Devendra",
         "Divya", "Farhan", "Gaurav", "Geeta", "Harsh", "Ishita", "Jyoti", "Kavita",
         "Kiran", "Lakshmi", "Manish", "Meera", "Nandini", "Naveen", "Neha", "Nikhil",
         "Pallavi", "Pankaj", "Poonam", "Prakash", "Priya", "Rajesh", "Rakesh", "Ravi",
         "Rekha", "Rohit", "Sandeep", "Sanjana", "Saraswati", "Shalini", "Shreya",
         "Siddharth", "Sneha", "Sunita", "Suresh", "Swati", "Tanvi", "Uday", "Vandana",
         "Varun", "Vikram", "Vinod", "Yashwant", "Zoya", "Abhishek", "Anjali", "Bikram",
         "Chandrika", "Dinesh", "Esha", "Ganesh", "Hemant"]

LAST = ["Sharma", "Verma", "Nair", "Iyer", "Reddy", "Rao", "Patel", "Desai", "Gupta",
        "Bose", "Chatterjee", "Mukherjee", "Banerjee", "Singh", "Kaur", "Menon",
        "Pillai", "Joshi", "Kulkarni", "Deshpande", "Mishra", "Tiwari", "Yadav",
        "Chauhan", "Bhattacharya", "Das", "Ghosh", "Kumar", "Prasad", "Naidu",
        "Shetty", "Hegde", "Kaushik", "Saxena", "Trivedi", "Pandey", "Bhat"]

LOCATIONS = ["New Delhi", "Kolkata", "Mumbai", "Chennai", "Bengaluru", "Hyderabad",
             "Ahmedabad", "Lucknow", "Bhopal", "Guwahati", "Jaipur", "Nagpur",
             "Thiruvananthapuram", "Greater Noida (NSSTA)", "Pune", "Chandigarh"]

QUALIFICATIONS = [
    ("M.Sc Statistics", ["sampling theory", "survey methodology", "applied statistics",
                         "biostatistics", "operations research"]),
    ("M.Stat", ["mathematical statistics", "sample surveys", "statistical inference"]),
    ("M.A Economics", ["econometrics", "development economics", "macroeconomics",
                       "public policy"]),
    ("M.Sc Mathematics", ["applied mathematics", "numerical analysis"]),
    ("M.Tech Computer Science", ["data engineering", "machine learning",
                                 "distributed systems", "information security"]),
    ("B.Tech Computer Science", ["software engineering", "cloud infrastructure"]),
    ("MBA", ["operations management", "public systems management"]),
    ("Ph.D Statistics", ["small area estimation", "time series econometrics",
                         "survey non-response"]),
    ("B.Sc Statistics", ["statistics and mathematics"]),
    ("M.Sc Economics", ["national accounts", "price statistics", "labour economics"]),
    ("M.Sc Geoinformatics", ["remote sensing", "spatial analysis"]),
]

ASSIGNMENTS = {
    "ROLE-FI": ["Canvassing NSS 80th round schedules in rural blocks of the district",
                "House-listing and first-stage enumeration for the urban frame survey",
                "CAPI-based field data capture and daily upload of completed schedules"],
    "ROLE-DPA": ["Scrutiny of returns and running standard validation programs on survey data",
                 "Data entry supervision and maintenance of processing logs for ASI returns"],
    "ROLE-JSO": ["Supervising field work and compiling district returns for consumer price data",
                 "First-level tabulation and scrutiny of PLFS schedules for the regional office",
                 "Coordinating enumerator training and monitoring field quality indicators"],
    "ROLE-SI": ["Collection and validation of retail price quotations for the CPI",
                "Compilation of subject-domain statistics and preparation of standard tables"],
    "ROLE-SSO": ["Preparing estimation and tabulation for the PLFS quarterly bulletin",
                 "Validating field returns and computing raising factors for the annual round",
                 "Drafting analytical notes on employment indicators for the division head",
                 "Maintaining the business register and processing ASI returns"],
    "ROLE-AD": ["Managing the survey design vertical for the upcoming consumption expenditure round",
                "Reviewing state-level estimates and coordinating with field operations divisions",
                "Leading the metadata standardisation project across survey instruments"],
    "ROLE-DD": ["Heading the price statistics division and owning the monthly CPI release",
                "Directing methodology decisions and quality assurance for the labour force survey",
                "Coordinating the SDG National Indicator Framework updates with line ministries"],
    "ROLE-DIR": ["Directing the economic statistics wing and the annual national accounts release",
                 "Leading the statistical system modernisation and capacity building programme"],
    "ROLE-DDG": ["Providing strategic direction across survey programmes and international engagement"],
    "ROLE-ECON": ["Producing macroeconomic analysis and validating quarterly GDP aggregates",
                  "Analysing price and labour series for the economic advisory note"],
    "ROLE-DATASCI": ["Building ML models for automatic coding of open-ended survey responses",
                     "Developing the data pipeline for administrative data integration",
                     "Prototyping web-scraped price collection and scanner data validation"],
    "ROLE-IT": ["Managing the survey processing infrastructure and cloud migration",
                "Running the security posture and API integrations for the data portal"],
    "ROLE-TRAINER": ["Designing and delivering the induction curriculum for new statistical officers",
                     "Evaluating training effectiveness and revising the TPAC calendar"],
    "ROLE-STATE": ["Compiling state domestic product estimates and coordinating district returns",
                   "Maintaining the state SDG indicator dashboard and agricultural statistics"],
}

ROLE_MIX = [
    ("ROLE-FI", 0.13), ("ROLE-DPA", 0.07), ("ROLE-JSO", 0.17), ("ROLE-SI", 0.09),
    ("ROLE-SSO", 0.16), ("ROLE-AD", 0.11), ("ROLE-DD", 0.07), ("ROLE-DIR", 0.03),
    ("ROLE-DDG", 0.01), ("ROLE-ECON", 0.03), ("ROLE-DATASCI", 0.04), ("ROLE-IT", 0.04),
    ("ROLE-TRAINER", 0.02), ("ROLE-STATE", 0.03),
]

ROLE_DEPT = {
    "ROLE-FI": ["National Statistical Office (NSO) - Field Operations Division"],
    "ROLE-DPA": ["National Statistical Office (NSO) - Data Processing Division"],
    "ROLE-IT": ["Computer Centre / IT Division"],
    "ROLE-DATASCI": ["Data Informatics & Innovation Division",
                     "National Statistical Office (NSO) - Survey Design & Research Division"],
    "ROLE-TRAINER": ["National Sample Survey Training Academy (NSSTA)"],
    "ROLE-STATE": ["State Directorate of Economics & Statistics"],
    "ROLE-ECON": ["National Accounts Division", "Price Statistics Division"],
}

_ROLE_LEVEL_YEARS = {1: (1, 8), 2: (2, 14), 3: (5, 20), 4: (8, 26), 5: (12, 30),
                     6: (18, 34), 7: (24, 36)}


def _pick_role(rng):
    r = rng.random()
    acc = 0.0
    for rid, w in ROLE_MIX:
        acc += w
        if r <= acc:
            return rid
    return ROLE_MIX[-1][0]


def _designation(role_id):
    from .roles import ROLE_BY_ID
    return ROLE_BY_ID[role_id]["name"]


def seed(n_officials=72, reset=False, seed_value=20260825):
    rng = random.Random(seed_value)
    db.init_db()

    if reset:
        for t in ("sessions", "assessments", "enrolments", "competency_scores",
                  "self_assessment", "trainings", "audit_log", "officials"):
            db.execute(f"DELETE FROM {t}")
        db.execute("DELETE FROM sqlite_sequence WHERE name IN "
                   "('officials','trainings','enrolments','assessments','audit_log')")

    if db.query("SELECT COUNT(*) n FROM officials", one=True)["n"] > 0:
        print("Database already seeded - pass --reset to rebuild.")
        return

    from .roles import ROLE_BY_ID

    now = datetime.now(timezone.utc)
    used_names, created = set(), []

    # ---- the two demo accounts, created first so they are predictable ------------
    demo_accounts = [
        dict(emp_code="MOSPI1001", name="Ananya Rao", email="learner@mospi.gov.in",
             password="learner123", role_id="ROLE-SSO", is_admin=0,
             department="National Statistical Office (NSO) - Survey Design & Research Division",
             location="New Delhi", years_experience=9, years_in_role=3,
             qualification="M.Sc Statistics",
             specialisation="sampling theory and survey methodology",
             current_assignment="Preparing estimation and tabulation for the PLFS quarterly "
                                "bulletin, validating field returns and computing raising "
                                "factors for the annual round"),
        dict(emp_code="MOSPI1002", name="Dr. Vikram Menon", email="admin@mospi.gov.in",
             password="admin123", role_id="ROLE-DIR", is_admin=1,
             department="Capacity Building & Coordination Division",
             location="New Delhi", years_experience=24, years_in_role=4,
             qualification="Ph.D Statistics", specialisation="small area estimation",
             current_assignment="Leading the statistical system modernisation and capacity "
                                "building programme across divisions and State Directorates"),
    ]

    for acc in demo_accounts:
        pwd = acc.pop("password")
        oid = db.execute(
            "INSERT INTO officials (emp_code, name, email, password_hash, role_id, "
            "designation, department, location, years_experience, years_in_role, "
            "qualification, specialisation, current_assignment, preferred_language, "
            "is_admin, igot_user_id, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (acc["emp_code"], acc["name"], acc["email"], db.hash_password(pwd),
             acc["role_id"], _designation(acc["role_id"]), acc["department"],
             acc["location"], acc["years_experience"], acc["years_in_role"],
             acc["qualification"], acc["specialisation"], acc["current_assignment"],
             "English", acc["is_admin"], f"igot-{acc['emp_code'].lower()}",
             db.now_iso(), db.now_iso()))
        created.append((oid, acc["role_id"], acc["years_in_role"]))
        used_names.add(acc["name"])

    # ---- the rest of the workforce ---------------------------------------------
    for i in range(n_officials - len(demo_accounts)):
        role_id = _pick_role(rng)
        role = ROLE_BY_ID[role_id]
        lo, hi = _ROLE_LEVEL_YEARS.get(role["level"], (3, 20))
        total_years = rng.randint(lo, hi)
        in_role = min(total_years, rng.randint(1, max(2, total_years // 2)))

        for _ in range(30):
            name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            if name not in used_names:
                break
        used_names.add(name)

        depts = ROLE_DEPT.get(role_id, DEPARTMENTS)
        dept = rng.choice(depts)
        qual, specs = rng.choice(QUALIFICATIONS)
        emp = f"MOSPI{2000 + i}"
        email = (name.lower().replace(" ", ".").replace("dr.", "")
                 + f"{i}@mospi.gov.in")

        oid = db.execute(
            "INSERT INTO officials (emp_code, name, email, password_hash, role_id, "
            "designation, department, location, years_experience, years_in_role, "
            "qualification, specialisation, current_assignment, preferred_language, "
            "is_admin, igot_user_id, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (emp, name, email, db.hash_password("demo1234"), role_id,
             _designation(role_id), dept, rng.choice(LOCATIONS), total_years, in_role,
             qual, rng.choice(specs),
             rng.choice(ASSIGNMENTS.get(role_id, ["General statistical duties"])),
             rng.choice(["English", "English", "Hindi"]), 0, f"igot-{emp.lower()}",
             db.now_iso(), db.now_iso()))
        created.append((oid, role_id, in_role))

    # ---- training history + enrolments -----------------------------------------
    courses_by_level = {}
    for c in COURSES:
        courses_by_level.setdefault(c["level"], []).append(c)

    for oid, role_id, in_role in created:
        role = ROLE_BY_ID[role_id]
        # Senior officers have longer training histories.
        n_past = rng.randint(0, 2 + role["level"])
        pool = list(COURSES)
        rng.shuffle(pool)

        # Bias the pool toward courses that teach this role's critical competencies.
        critical = set(role.get("critical", []))
        pool.sort(key=lambda c: -len(critical & set(c["competencies"])) + rng.random() * 0.9)

        chosen = pool[:n_past]
        for c in chosen:
            year = now.year - rng.randint(0, 6)
            db.execute("INSERT INTO trainings (official_id, course_id, title, year) "
                       "VALUES (?,?,?,?)", (oid, c["id"], c["title"], year))
            enrolled = now - timedelta(days=rng.randint(120, 1500))
            pre = rng.randint(28, 62)
            post = min(98, pre + rng.randint(8, 40))
            db.execute(
                "INSERT OR IGNORE INTO enrolments (official_id, course_id, status, progress,"
                " hours, pre_score, post_score, enrolled_on, completed_on, source) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (oid, c["id"], "completed", 100.0, c["duration_hours"], pre, post,
                 enrolled.isoformat(timespec="seconds"),
                 (enrolled + timedelta(days=rng.randint(10, 90))).isoformat(timespec="seconds"),
                 "igot" if c["source"] == "igot" else "nssta"))

        # Some officers currently have something in progress, some have dropped off.
        for c in pool[n_past:n_past + rng.randint(0, 2)]:
            status = "in_progress" if rng.random() < 0.75 else "enrolled"
            progress = rng.randint(10, 85) if status == "in_progress" else 0
            db.execute(
                "INSERT OR IGNORE INTO enrolments (official_id, course_id, status, progress,"
                " hours, enrolled_on, source) VALUES (?,?,?,?,?,?,?)",
                (oid, c["id"], status, progress,
                 round(c["duration_hours"] * progress / 100.0, 1),
                 (now - timedelta(days=rng.randint(5, 120))).isoformat(timespec="seconds"),
                 "igot" if c["source"] == "igot" else "nssta"))

        # A minority have taken platform assessments, giving objective evidence.
        if rng.random() < 0.45:
            for c in rng.sample(COMPETENCIES, rng.randint(1, 4)):
                db.execute(
                    "INSERT OR IGNORE INTO competency_scores (official_id, competency_id, "
                    "score, source, updated_at) VALUES (?,?,?,?,?)",
                    (oid, c["id"], rng.randint(30, 95), "assessment:seed", db.now_iso()))

    n = db.query("SELECT COUNT(*) n FROM officials", one=True)["n"]
    e = db.query("SELECT COUNT(*) n FROM enrolments", one=True)["n"]
    t = db.query("SELECT COUNT(*) n FROM trainings", one=True)["n"]
    print(f"Seeded {n} officials, {t} training records, {e} enrolments.")
    print("  Learner login : learner@mospi.gov.in / learner123")
    print("  Admin login   : admin@mospi.gov.in  / admin123")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--officials", type=int, default=72)
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()
    seed(args.officials, reset=args.reset)


if __name__ == "__main__":
    main()
