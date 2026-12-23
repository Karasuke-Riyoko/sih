"""
Job-role competency targets for the Official Statistical System.

Each role declares:
  * a *baseline* expected proficiency per competency domain, and
  * explicit *targets* that override the baseline for competencies central to the role.

The full target profile for a role is baseline-expanded then overridden, so we get a
complete competency -> expected-level map for every role without hand-writing a
46 x 14 matrix. `critical` competencies carry double weight in gap prioritisation.
"""

from .competencies import COMPETENCIES, COMPETENCY_BY_ID

ROLES = [
    {
        "id": "ROLE-FI",
        "name": "Field Investigator / Junior Investigator",
        "level": 1,
        "group": "Field Operations",
        "description": "Canvasses survey schedules in the field, performs house-listing and "
                       "first-level data capture on CAPI devices.",
        "baseline": {"statistical": 2, "technical": 1, "governance": 1, "behavioural": 2},
        "targets": {
            "STA-SURVEY-DESIGN": 3, "STA-CENSUS": 3, "STA-DATA-QUALITY": 2,
            "TEC-GIS": 2, "GOV-PRIVACY": 2, "GOV-CYBER": 2,
            "BEH-COMMUNICATION": 3, "BEH-ETHICS": 3, "BEH-TEAM": 3,
        },
        "critical": ["STA-SURVEY-DESIGN", "STA-CENSUS", "BEH-ETHICS", "GOV-PRIVACY"],
        "next_roles": ["ROLE-JSO"],
    },
    {
        "id": "ROLE-DPA",
        "name": "Data Processing Assistant",
        "level": 1,
        "group": "Data Processing",
        "description": "Data entry validation, scrutiny of returns, running standard processing "
                       "programs and maintaining processing logs.",
        "baseline": {"statistical": 2, "technical": 2, "governance": 1, "behavioural": 2},
        "targets": {
            "STA-DATA-QUALITY": 3, "TEC-SQL": 3, "TEC-PYTHON": 2, "TEC-SPSS": 2,
            "GOV-CYBER": 2, "GOV-RECORDS": 2, "BEH-PROBLEM": 2,
        },
        "critical": ["STA-DATA-QUALITY", "TEC-SQL"],
        "next_roles": ["ROLE-JSO"],
    },
    {
        "id": "ROLE-JSO",
        "name": "Junior Statistical Officer (JSO)",
        "level": 2,
        "group": "Statistical Cadre",
        "description": "Supervises field work, performs first-level tabulation and scrutiny, "
                       "compiles district/regional returns.",
        "baseline": {"statistical": 3, "technical": 2, "governance": 2, "behavioural": 2},
        "targets": {
            "STA-SURVEY-DESIGN": 3, "STA-SAMPLING": 3, "STA-DATA-QUALITY": 3,
            "TEC-SQL": 3, "TEC-PYTHON": 2, "TEC-VIZ": 2, "TEC-GIS": 2,
            "GOV-CYBER": 2, "GOV-PRIVACY": 2,
            "BEH-COMMUNICATION": 3, "BEH-TEAM": 3, "BEH-ETHICS": 3,
        },
        "critical": ["STA-SAMPLING", "STA-DATA-QUALITY", "TEC-SQL"],
        "next_roles": ["ROLE-SSO"],
    },
    {
        "id": "ROLE-SI",
        "name": "Statistical Investigator Grade-II",
        "level": 2,
        "group": "Statistical Cadre",
        "description": "Collects and validates subject-domain statistics, prepares standard "
                       "tables and assists in survey supervision.",
        "baseline": {"statistical": 3, "technical": 2, "governance": 2, "behavioural": 2},
        "targets": {
            "STA-SURVEY-DESIGN": 3, "STA-DATA-QUALITY": 3, "STA-PRICE": 3,
            "TEC-PYTHON": 2, "TEC-SQL": 3, "TEC-VIZ": 3,
            "BEH-COMMUNICATION": 3,
        },
        "critical": ["STA-DATA-QUALITY", "STA-PRICE"],
        "next_roles": ["ROLE-SSO"],
    },
    {
        "id": "ROLE-SSO",
        "name": "Senior Statistical Officer (SSO)",
        "level": 3,
        "group": "Statistical Cadre",
        "description": "Independently handles a statistical subject area, performs estimation "
                       "with complex designs and drafts analytical notes.",
        "baseline": {"statistical": 3, "technical": 3, "governance": 2, "behavioural": 3},
        "targets": {
            "STA-SAMPLING": 4, "STA-SURVEY-DESIGN": 4, "STA-DATA-QUALITY": 4,
            "STA-METADATA": 3, "STA-TIMESERIES": 3, "STA-DISSEMINATION": 3,
            "TEC-PYTHON": 3, "TEC-R": 3, "TEC-SQL": 3, "TEC-VIZ": 3, "TEC-ML": 2,
            "GOV-PRIVACY": 3, "GOV-CYBER": 3,
            "BEH-COMMUNICATION": 4, "BEH-PROJECT": 3, "BEH-DECISION": 3,
        },
        "critical": ["STA-SAMPLING", "STA-SURVEY-DESIGN", "STA-DATA-QUALITY", "TEC-PYTHON"],
        "next_roles": ["ROLE-AD"],
    },
    {
        "id": "ROLE-AD",
        "name": "Assistant Director (Statistics)",
        "level": 4,
        "group": "Indian Statistical Service",
        "description": "Manages a survey division or subject vertical, designs instruments, "
                       "reviews estimates and coordinates with field offices.",
        "baseline": {"statistical": 4, "technical": 3, "governance": 3, "behavioural": 3},
        "targets": {
            "STA-SAMPLING": 4, "STA-SURVEY-DESIGN": 4, "STA-DATA-QUALITY": 4,
            "STA-METADATA": 4, "STA-SDG": 3, "STA-DISSEMINATION": 4, "STA-TIMESERIES": 3,
            "TEC-PYTHON": 3, "TEC-R": 3, "TEC-SQL": 3, "TEC-VIZ": 4, "TEC-ML": 3,
            "TEC-API": 3, "TEC-OPENDATA": 3, "TEC-GIS": 3, "TEC-CLOUD": 2,
            "GOV-PRIVACY": 4, "GOV-CYBER": 3, "GOV-DPI": 3, "GOV-EGOV": 3,
            "BEH-PROJECT": 4, "BEH-COMMUNICATION": 4, "BEH-STAKEHOLDER": 4,
            "BEH-LEADERSHIP": 3, "BEH-DECISION": 4, "BEH-TRAINING": 3,
        },
        "critical": ["STA-SURVEY-DESIGN", "STA-SAMPLING", "STA-METADATA",
                     "BEH-PROJECT", "TEC-VIZ", "GOV-PRIVACY"],
        "next_roles": ["ROLE-DD"],
    },
    {
        "id": "ROLE-DD",
        "name": "Deputy Director (Statistics)",
        "level": 5,
        "group": "Indian Statistical Service",
        "description": "Heads a statistical division, owns methodology decisions, release "
                       "quality and inter-ministry coordination for a subject area.",
        "baseline": {"statistical": 4, "technical": 3, "governance": 3, "behavioural": 4},
        "targets": {
            "STA-SAMPLING": 5, "STA-SURVEY-DESIGN": 5, "STA-DATA-QUALITY": 5,
            "STA-NATIONAL-ACCOUNTS": 4, "STA-METADATA": 4, "STA-SDG": 4,
            "STA-DISSEMINATION": 4, "STA-TIMESERIES": 4,
            "TEC-ML": 3, "TEC-CLOUD": 3, "TEC-BIGDATA": 3, "TEC-API": 3,
            "TEC-OPENDATA": 4, "TEC-VIZ": 4,
            "GOV-PRIVACY": 4, "GOV-CYBER": 4, "GOV-DPI": 3, "GOV-PROCURE": 3,
            "GOV-GOVCLOUD": 3, "GOV-EGOV": 4,
            "BEH-LEADERSHIP": 4, "BEH-PROJECT": 4, "BEH-STAKEHOLDER": 4,
            "BEH-CHANGE": 4, "BEH-DECISION": 4, "BEH-ETHICS": 5, "BEH-TRAINING": 4,
        },
        "critical": ["STA-DATA-QUALITY", "STA-SAMPLING", "BEH-LEADERSHIP",
                     "BEH-STAKEHOLDER", "GOV-PRIVACY", "TEC-BIGDATA"],
        "next_roles": ["ROLE-DIR"],
    },
    {
        "id": "ROLE-DIR",
        "name": "Director (Statistics)",
        "level": 6,
        "group": "Indian Statistical Service",
        "description": "Directs a wing of the statistical office, accountable for national "
                       "releases, modernisation programmes and workforce capability.",
        "baseline": {"statistical": 4, "technical": 3, "governance": 4, "behavioural": 5},
        "targets": {
            "STA-NATIONAL-ACCOUNTS": 5, "STA-SDG": 5, "STA-DISSEMINATION": 5,
            "STA-METADATA": 4, "STA-DATA-QUALITY": 5,
            "TEC-ML": 3, "TEC-BIGDATA": 4, "TEC-CLOUD": 3, "TEC-OPENDATA": 4,
            "GOV-DPI": 4, "GOV-PRIVACY": 5, "GOV-EGOV": 4, "GOV-PROCURE": 4,
            "GOV-GOVCLOUD": 4, "GOV-CYBER": 4,
            "BEH-LEADERSHIP": 5, "BEH-CHANGE": 5, "BEH-STAKEHOLDER": 5,
            "BEH-DECISION": 5, "BEH-ETHICS": 5, "BEH-COMMUNICATION": 5,
        },
        "critical": ["BEH-LEADERSHIP", "BEH-CHANGE", "STA-SDG", "GOV-DPI", "TEC-BIGDATA"],
        "next_roles": ["ROLE-DDG"],
    },
    {
        "id": "ROLE-DDG",
        "name": "Deputy Director General",
        "level": 7,
        "group": "Senior Management",
        "description": "Provides strategic direction across statistical programmes, represents "
                       "the office in national and international fora.",
        "baseline": {"statistical": 4, "technical": 3, "governance": 4, "behavioural": 5},
        "targets": {
            "STA-NATIONAL-ACCOUNTS": 5, "STA-SDG": 5, "STA-METADATA": 5,
            "STA-DISSEMINATION": 5, "STA-DATA-QUALITY": 5,
            "TEC-BIGDATA": 4, "TEC-ML": 4, "TEC-OPENDATA": 5,
            "GOV-DPI": 5, "GOV-PRIVACY": 5, "GOV-EGOV": 5, "GOV-PROCURE": 4,
            "BEH-LEADERSHIP": 5, "BEH-CHANGE": 5, "BEH-STAKEHOLDER": 5,
            "BEH-ETHICS": 5, "BEH-DECISION": 5, "BEH-COMMUNICATION": 5,
        },
        "critical": ["BEH-LEADERSHIP", "STA-SDG", "GOV-DPI", "BEH-STAKEHOLDER"],
        "next_roles": [],
    },
    {
        "id": "ROLE-ECON",
        "name": "Economic Adviser / Senior Economist",
        "level": 5,
        "group": "Economic Analysis",
        "description": "Produces macroeconomic analysis from official statistics, advises on "
                       "policy implications and validates national aggregates.",
        "baseline": {"statistical": 4, "technical": 3, "governance": 2, "behavioural": 4},
        "targets": {
            "STA-NATIONAL-ACCOUNTS": 5, "STA-PRICE": 5, "STA-TIMESERIES": 5,
            "STA-LABOUR": 4, "STA-INDUSTRIAL": 4, "STA-DISSEMINATION": 4,
            "TEC-R": 4, "TEC-PYTHON": 4, "TEC-STATA": 4, "TEC-VIZ": 4, "TEC-ML": 3,
            "BEH-COMMUNICATION": 5, "BEH-DECISION": 5,
        },
        "critical": ["STA-NATIONAL-ACCOUNTS", "STA-TIMESERIES", "STA-PRICE", "TEC-STATA"],
        "next_roles": ["ROLE-DIR"],
    },
    {
        "id": "ROLE-DATASCI",
        "name": "Data Scientist / Analytics Officer",
        "level": 4,
        "group": "Data Science Unit",
        "description": "Applies ML, alternative data and automation to statistical production; "
                       "builds analytical products and data pipelines.",
        "baseline": {"statistical": 3, "technical": 4, "governance": 3, "behavioural": 3},
        "targets": {
            "TEC-PYTHON": 5, "TEC-ML": 5, "TEC-SQL": 4, "TEC-BIGDATA": 4,
            "TEC-CLOUD": 4, "TEC-DATAENG": 4, "TEC-VIZ": 4, "TEC-API": 4,
            "TEC-GIS": 3, "TEC-R": 3,
            "STA-SAMPLING": 3, "STA-DATA-QUALITY": 4, "STA-METADATA": 3,
            "GOV-PRIVACY": 4, "GOV-CYBER": 3, "GOV-GOVCLOUD": 3,
            "BEH-PROBLEM": 4, "BEH-COMMUNICATION": 3,
        },
        "critical": ["TEC-ML", "TEC-PYTHON", "TEC-BIGDATA", "GOV-PRIVACY"],
        "next_roles": ["ROLE-DD"],
    },
    {
        "id": "ROLE-IT",
        "name": "Systems / IT Officer (NIC)",
        "level": 4,
        "group": "Technology Services",
        "description": "Runs the statistical office's applications and infrastructure, manages "
                       "security posture, integrations and cloud deployment.",
        "baseline": {"statistical": 2, "technical": 4, "governance": 4, "behavioural": 3},
        "targets": {
            "TEC-CLOUD": 5, "TEC-API": 5, "TEC-SQL": 4, "TEC-DATAENG": 4,
            "TEC-PYTHON": 3, "TEC-OPENDATA": 4,
            "GOV-CYBER": 5, "GOV-GOVCLOUD": 5, "GOV-ESIGN": 4, "GOV-EGOV": 4,
            "GOV-PRIVACY": 4, "GOV-PROCURE": 4,
            "BEH-PROJECT": 4, "BEH-PROBLEM": 4,
        },
        "critical": ["GOV-CYBER", "TEC-CLOUD", "GOV-GOVCLOUD", "TEC-API"],
        "next_roles": ["ROLE-DD"],
    },
    {
        "id": "ROLE-TRAINER",
        "name": "Faculty / Training Officer (NSSTA)",
        "level": 4,
        "group": "Training & Capacity Building",
        "description": "Designs and delivers training programmes for the statistical system, "
                       "develops curricula and evaluates learning outcomes.",
        "baseline": {"statistical": 4, "technical": 3, "governance": 3, "behavioural": 4},
        "targets": {
            "BEH-TRAINING": 5, "BEH-COMMUNICATION": 5, "BEH-CHANGE": 4,
            "STA-SAMPLING": 4, "STA-SURVEY-DESIGN": 4, "STA-DATA-QUALITY": 4,
            "STA-METADATA": 4,
            "TEC-PYTHON": 3, "TEC-R": 3, "TEC-VIZ": 4, "TEC-ML": 3,
            "GOV-PRIVACY": 3,
        },
        "critical": ["BEH-TRAINING", "BEH-COMMUNICATION", "STA-SAMPLING"],
        "next_roles": ["ROLE-DD"],
    },
    {
        "id": "ROLE-STATE",
        "name": "State Directorate Statistical Officer",
        "level": 3,
        "group": "State Statistical System",
        "description": "Compiles state-level statistics, coordinates with districts and "
                       "aligns state series with national standards.",
        "baseline": {"statistical": 3, "technical": 2, "governance": 2, "behavioural": 3},
        "targets": {
            "STA-NATIONAL-ACCOUNTS": 4, "STA-AGRI": 4, "STA-PRICE": 3,
            "STA-DATA-QUALITY": 4, "STA-METADATA": 3, "STA-SDG": 4,
            "TEC-SQL": 3, "TEC-VIZ": 3, "TEC-PYTHON": 2, "TEC-GIS": 3,
            "TEC-OPENDATA": 3,
            "BEH-STAKEHOLDER": 4, "BEH-COMMUNICATION": 3, "BEH-PROJECT": 3,
        },
        "critical": ["STA-SDG", "STA-AGRI", "BEH-STAKEHOLDER", "STA-DATA-QUALITY"],
        "next_roles": ["ROLE-AD"],
    },
]

ROLE_BY_ID = {r["id"]: r for r in ROLES}


def target_profile(role_id):
    """Return {competency_id: target_level} covering every competency for a role."""
    role = ROLE_BY_ID.get(role_id)
    if role is None:
        return {c["id"]: 2 for c in COMPETENCIES}
    baseline = role["baseline"]
    profile = {c["id"]: baseline.get(c["domain"], 2) for c in COMPETENCIES}
    profile.update(role.get("targets", {}))
    return profile


def criticality(role_id, competency_id):
    """Weight applied to a gap: critical competencies count double."""
    role = ROLE_BY_ID.get(role_id)
    if role and competency_id in role.get("critical", []):
        return 2.0
    return 1.0


def next_role_ids(role_id):
    role = ROLE_BY_ID.get(role_id)
    return role.get("next_roles", []) if role else []


DEPARTMENTS = [
    "National Statistical Office (NSO) - Survey Design & Research Division",
    "National Statistical Office (NSO) - Field Operations Division",
    "National Statistical Office (NSO) - Data Processing Division",
    "National Statistical Office (NSO) - Social Statistics Division",
    "National Statistical Office (NSO) - Economic Statistics Division",
    "National Accounts Division",
    "Price Statistics Division",
    "Computer Centre / IT Division",
    "National Sample Survey Training Academy (NSSTA)",
    "State Directorate of Economics & Statistics",
    "Capacity Building & Coordination Division",
    "Data Informatics & Innovation Division",
]

# Departmental strategic priorities steer recommendations (competency -> boost weight).
DEPARTMENT_PRIORITIES = {
    "National Statistical Office (NSO) - Survey Design & Research Division":
        ["STA-SAMPLING", "STA-SURVEY-DESIGN", "TEC-ML", "STA-DATA-QUALITY"],
    "National Statistical Office (NSO) - Field Operations Division":
        ["STA-CENSUS", "TEC-GIS", "GOV-PRIVACY", "BEH-PROJECT"],
    "National Statistical Office (NSO) - Data Processing Division":
        ["TEC-DATAENG", "TEC-SQL", "TEC-PYTHON", "STA-DATA-QUALITY"],
    "National Statistical Office (NSO) - Social Statistics Division":
        ["STA-LABOUR", "STA-SDG", "TEC-VIZ"],
    "National Statistical Office (NSO) - Economic Statistics Division":
        ["STA-INDUSTRIAL", "STA-TIMESERIES", "TEC-BIGDATA"],
    "National Accounts Division":
        ["STA-NATIONAL-ACCOUNTS", "STA-TIMESERIES", "TEC-R"],
    "Price Statistics Division":
        ["STA-PRICE", "TEC-BIGDATA", "TEC-PYTHON"],
    "Computer Centre / IT Division":
        ["TEC-CLOUD", "GOV-CYBER", "TEC-API", "GOV-GOVCLOUD"],
    "National Sample Survey Training Academy (NSSTA)":
        ["BEH-TRAINING", "TEC-ML", "TEC-VIZ"],
    "State Directorate of Economics & Statistics":
        ["STA-SDG", "STA-AGRI", "TEC-OPENDATA"],
    "Capacity Building & Coordination Division":
        ["BEH-TRAINING", "BEH-CHANGE", "BEH-STAKEHOLDER"],
    "Data Informatics & Innovation Division":
        ["TEC-ML", "TEC-BIGDATA", "TEC-CLOUD", "GOV-DPI"],
}
