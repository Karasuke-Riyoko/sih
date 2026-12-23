"""
Learning-resource catalogue.

Two sources are modelled, exactly as the problem statement requires:

  * ``igot``       - courses from the iGOT Karmayogi repository (Karmayogi Bharat).
  * ``nssta_tpac`` - training programmes recommended by NSSTA's Training Policy and
                     Advisory Committee (TPAC) annual calendar.

In DEMO mode this module is the catalogue. In LIVE mode ``backend.igot`` replaces the
``igot`` slice with the response of the real iGOT Karmayogi content API - the record
shape below is deliberately the shape that adapter normalises to.

Compact tuple format (expanded to dicts at import):
    (id, title, provider, source, level, hours, description, {competency: delivered_level},
     languages, modality, rating)
"""

_L = ["English", "Hindi"]
_LM = ["English", "Hindi", "Bengali", "Tamil", "Telugu", "Marathi"]

_RAW = [
    # ---------------------------------------------------------------- statistical (iGOT)
    ("IGOT-ST-101", "Foundations of Official Statistics", "NSSTA via iGOT Karmayogi", "igot",
     "Foundation", 12,
     "Introduces the Indian Statistical System, the Collection of Statistics Act, the UN Fundamental "
     "Principles of Official Statistics, and the roles of MoSPI, NSO and State Directorates.",
     {"STA-METADATA": 2, "BEH-ETHICS": 3, "STA-DISSEMINATION": 2}, _LM, "Self-paced", 4.5),

    ("IGOT-ST-102", "Survey Design and Questionnaire Construction", "NSSTA via iGOT Karmayogi", "igot",
     "Intermediate", 20,
     "End-to-end design of household and establishment surveys: concepts and definitions, schedule "
     "design, question wording, pre-testing, pilot studies and field instructions.",
     {"STA-SURVEY-DESIGN": 4, "STA-DATA-QUALITY": 3, "BEH-COMMUNICATION": 2}, _L, "Blended", 4.6),

    ("IGOT-ST-103", "Sampling Techniques for Large-Scale Surveys", "ISI via iGOT Karmayogi", "igot",
     "Intermediate", 24,
     "Simple random, stratified, systematic, cluster and multi-stage designs; PPS selection; frame "
     "construction; design weights and raising factors; variance estimation for complex designs.",
     {"STA-SAMPLING": 4, "STA-SURVEY-DESIGN": 3}, _L, "Blended", 4.7),

    ("IGOT-ST-104", "Advanced Sampling and Small Area Estimation", "ISI via iGOT Karmayogi", "igot",
     "Advanced", 30,
     "Model-assisted estimation, calibration, replication variance methods, and small area estimation "
     "techniques (Fay-Herriot, unit-level models) for district-level statistics.",
     {"STA-SAMPLING": 5, "TEC-R": 3, "STA-DATA-QUALITY": 4}, _L, "Instructor-led", 4.4),

    ("IGOT-ST-105", "National Accounts Statistics under SNA 2008", "NAD via iGOT Karmayogi", "igot",
     "Advanced", 28,
     "Conceptual framework of SNA 2008, GVA/GDP compilation by production and expenditure approach, "
     "supply-use tables, deflation techniques and base-year revision methodology.",
     {"STA-NATIONAL-ACCOUNTS": 5, "STA-PRICE": 3, "STA-TIMESERIES": 2}, _L, "Instructor-led", 4.3),

    ("IGOT-ST-106", "Consumer and Wholesale Price Index Compilation", "Price Stats Division via iGOT", "igot",
     "Intermediate", 18,
     "Index number theory, CPI and WPI compilation, price collection protocols, quality adjustment, "
     "weight diagrams and base revision.",
     {"STA-PRICE": 4, "STA-DATA-QUALITY": 3}, _L, "Self-paced", 4.2),

    ("IGOT-ST-107", "Labour Force Statistics and PLFS Methodology", "NSO via iGOT Karmayogi", "igot",
     "Intermediate", 16,
     "ICLS labour force concepts, usual and current weekly status, PLFS sampling and estimation, "
     "informal sector measurement and key labour market indicators.",
     {"STA-LABOUR": 4, "STA-SAMPLING": 3, "STA-DISSEMINATION": 2}, _LM, "Self-paced", 4.4),

    ("IGOT-ST-108", "Agricultural Statistics and Crop Estimation", "DES via iGOT Karmayogi", "igot",
     "Intermediate", 18,
     "Area and yield estimation, General Crop Estimation Surveys, crop cutting experiments, land use "
     "classification and the use of remote sensing in crop statistics.",
     {"STA-AGRI": 4, "TEC-GIS": 2, "STA-SAMPLING": 3}, _LM, "Blended", 4.1),

    ("IGOT-ST-109", "Industrial Statistics: ASI and IIP", "NSO via iGOT Karmayogi", "igot",
     "Intermediate", 16,
     "Annual Survey of Industries frame and methodology, IIP compilation and revision, business "
     "register maintenance and NIC-based classification of economic activity.",
     {"STA-INDUSTRIAL": 4, "STA-METADATA": 3}, _L, "Self-paced", 4.0),

    ("IGOT-ST-110", "SDG National Indicator Framework and Reporting", "MoSPI via iGOT Karmayogi", "igot",
     "Intermediate", 14,
     "The SDG global framework and India's National Indicator Framework, tier classification, data "
     "gap assessment, disaggregation requirements and Voluntary National Review reporting.",
     {"STA-SDG": 4, "STA-DISSEMINATION": 3, "BEH-STAKEHOLDER": 2}, _LM, "Self-paced", 4.5),

    ("IGOT-ST-111", "Metadata Standards: SDMX, DDI and GSBPM", "MoSPI via iGOT Karmayogi", "igot",
     "Advanced", 20,
     "Applying SDMX for data and metadata exchange, DDI for microdata documentation, and the GSBPM/GSIM "
     "models to describe and standardise statistical business processes.",
     {"STA-METADATA": 5, "TEC-API": 3, "TEC-OPENDATA": 3}, _L, "Instructor-led", 4.2),

    ("IGOT-ST-112", "Data Quality Assurance in Official Statistics", "NSSTA via iGOT Karmayogi", "igot",
     "Intermediate", 16,
     "National Quality Assurance Framework, quality dimensions, editing and imputation strategies, "
     "outlier detection, coherence checks and preparation of quality reports.",
     {"STA-DATA-QUALITY": 4, "TEC-PYTHON": 2, "STA-METADATA": 3}, _L, "Blended", 4.6),

    ("IGOT-ST-113", "Census Operations and Field Management", "ORGI via iGOT Karmayogi", "igot",
     "Intermediate", 20,
     "Planning large enumeration operations, house-listing, enumeration block management, CAPI "
     "deployment, supervisor protocols and coverage error control.",
     {"STA-CENSUS": 4, "BEH-PROJECT": 3, "TEC-GIS": 2}, _LM, "Blended", 4.3),

    ("IGOT-ST-114", "Time Series Analysis and Seasonal Adjustment", "ISI via iGOT Karmayogi", "igot",
     "Advanced", 26,
     "ARIMA and SARIMA modelling, X-13ARIMA-SEATS seasonal adjustment, trend-cycle decomposition, "
     "nowcasting and construction of leading economic indicators.",
     {"STA-TIMESERIES": 5, "TEC-R": 3, "TEC-PYTHON": 3}, _L, "Instructor-led", 4.4),

    ("IGOT-ST-115", "Statistical Dissemination and Microdata Release", "MoSPI via iGOT Karmayogi", "igot",
     "Intermediate", 12,
     "Release calendars, press note drafting, statistical disclosure control, anonymisation for public "
     "use files and communicating uncertainty to non-technical audiences.",
     {"STA-DISSEMINATION": 4, "GOV-PRIVACY": 3, "BEH-COMMUNICATION": 3}, _L, "Self-paced", 4.1),

    # ------------------------------------------------------------------ technical (iGOT)
    ("IGOT-TE-201", "Python for Government Data Analysis", "NIC via iGOT Karmayogi", "igot",
     "Foundation", 20,
     "Python fundamentals for officials: data types, control flow, pandas dataframes, cleaning "
     "official datasets, and producing tabulations and charts from survey data.",
     {"TEC-PYTHON": 3, "TEC-VIZ": 2}, _LM, "Self-paced", 4.7),

    ("IGOT-TE-202", "Advanced Python: Automating Statistical Pipelines", "NIC via iGOT Karmayogi", "igot",
     "Advanced", 28,
     "Modular Python, testing, packaging, reproducible pipelines, scheduled jobs and automating "
     "recurring tabulation and validation for statistical releases.",
     {"TEC-PYTHON": 5, "TEC-DATAENG": 3, "STA-DATA-QUALITY": 3}, _L, "Blended", 4.5),

    ("IGOT-TE-203", "R and the survey Package for Complex Designs", "ISI via iGOT Karmayogi", "igot",
     "Intermediate", 22,
     "R and tidyverse for statistical work, svydesign objects, design-based estimation of means, "
     "totals and ratios with correct standard errors, and R Markdown reporting.",
     {"TEC-R": 4, "STA-SAMPLING": 3}, _L, "Blended", 4.4),

    ("IGOT-TE-204", "SQL and Database Management for Statistical Systems", "NIC via iGOT Karmayogi", "igot",
     "Foundation", 16,
     "Relational modelling, SELECT/JOIN/aggregate queries, indexing and query optimisation, and "
     "designing databases for survey data storage and retrieval.",
     {"TEC-SQL": 4}, _LM, "Self-paced", 4.6),

    ("IGOT-TE-205", "Stata for Survey Data Analysis", "IIPS via iGOT Karmayogi", "igot",
     "Intermediate", 18,
     "Stata do-file discipline, svyset for complex survey estimation, panel data commands and "
     "reproducible econometric workflows.",
     {"TEC-STATA": 4, "STA-SAMPLING": 3}, _L, "Self-paced", 4.0),

    ("IGOT-TE-206", "SPSS for Statistical Officers", "NSSTA via iGOT Karmayogi", "igot",
     "Foundation", 12,
     "SPSS interface and syntax, data preparation, recoding, descriptive and inferential procedures, "
     "and the Complex Samples module.",
     {"TEC-SPSS": 3}, _L, "Self-paced", 3.9),

    ("IGOT-TE-207", "SAS Programming for Large Datasets", "NIC via iGOT Karmayogi", "igot",
     "Intermediate", 20,
     "SAS DATA step processing, PROC SURVEYMEANS and SURVEYFREQ, macro programming and efficient "
     "handling of very large statistical datasets.",
     {"TEC-SAS": 4, "STA-SAMPLING": 2}, _L, "Self-paced", 3.8),

    ("IGOT-TE-208", "GIS and Geospatial Analysis for Official Statistics", "NRSC via iGOT Karmayogi", "igot",
     "Intermediate", 22,
     "QGIS workflows, coordinate systems, geocoding of sampling frames, spatial joins, thematic "
     "mapping and integrating satellite data into statistical products.",
     {"TEC-GIS": 4, "TEC-VIZ": 3, "STA-AGRI": 2}, _L, "Blended", 4.5),

    ("IGOT-TE-209", "Data Visualization and Dashboard Design", "NIC via iGOT Karmayogi", "igot",
     "Intermediate", 14,
     "Choosing the right chart, visual grammar, accessible and colour-blind-safe design, dashboard "
     "layout principles, and building public-facing data portals.",
     {"TEC-VIZ": 4, "STA-DISSEMINATION": 3, "BEH-COMMUNICATION": 2}, _LM, "Self-paced", 4.6),

    ("IGOT-TE-210", "Machine Learning Foundations for Public Servants", "iGOT Karmayogi", "igot",
     "Foundation", 16,
     "What ML is and is not, supervised vs unsupervised learning, training and validation, common "
     "pitfalls, and where ML genuinely helps in government processes.",
     {"TEC-ML": 3, "BEH-DECISION": 2}, _LM, "Self-paced", 4.7),

    ("IGOT-TE-211", "Applied Machine Learning for Statistical Production", "ISI via iGOT Karmayogi", "igot",
     "Advanced", 32,
     "ML for editing and imputation, automatic coding of open-ended responses using NLP, outlier "
     "detection, model governance and responsible AI in official statistics.",
     {"TEC-ML": 5, "TEC-PYTHON": 4, "STA-DATA-QUALITY": 4, "GOV-PRIVACY": 3}, _L, "Instructor-led", 4.5),

    ("IGOT-TE-212", "Large Language Models in Government: Applications and Risks", "iGOT Karmayogi", "igot",
     "Intermediate", 12,
     "How LLMs work at a conceptual level, prompt design, retrieval augmentation, hallucination risk, "
     "data protection concerns and safe adoption patterns for government use cases.",
     {"TEC-ML": 4, "GOV-PRIVACY": 3, "BEH-CHANGE": 2}, _LM, "Self-paced", 4.8),

    ("IGOT-TE-213", "Cloud Computing Essentials for Government", "NIC via iGOT Karmayogi", "igot",
     "Foundation", 14,
     "Cloud service and deployment models, virtual machines and storage, containers, scalability, "
     "and cost-aware architecture choices for government workloads.",
     {"TEC-CLOUD": 3, "GOV-GOVCLOUD": 2}, _LM, "Self-paced", 4.4),

    ("IGOT-TE-214", "Containers and Kubernetes for Government Workloads", "NIC via iGOT Karmayogi", "igot",
     "Advanced", 24,
     "Docker images, container registries, Kubernetes deployments and services, scaling and "
     "operational practices for hosting statistical applications.",
     {"TEC-CLOUD": 5, "TEC-DATAENG": 3, "GOV-GOVCLOUD": 3}, _L, "Blended", 4.3),

    ("IGOT-TE-215", "REST API Design and Integration", "NIC via iGOT Karmayogi", "igot",
     "Intermediate", 16,
     "Designing and consuming REST APIs, JSON payloads, authentication and tokens, versioning, "
     "OpenAPI documentation and integrating with NDAP and line-ministry systems.",
     {"TEC-API": 4, "TEC-OPENDATA": 3}, _L, "Self-paced", 4.4),

    ("IGOT-TE-216", "Open Data, NDSAP and the National Data Platform", "MoSPI via iGOT Karmayogi", "igot",
     "Intermediate", 12,
     "NDSAP obligations, publishing to data.gov.in and NDAP, FAIR data principles, open licensing "
     "and building machine-readable catalogues.",
     {"TEC-OPENDATA": 4, "STA-METADATA": 3, "STA-DISSEMINATION": 3}, _L, "Self-paced", 4.2),

    ("IGOT-TE-217", "Big Data and Alternative Data Sources in Statistics", "ISI via iGOT Karmayogi", "igot",
     "Advanced", 26,
     "Using administrative registers, scanner data, web-scraped prices, mobile and satellite data; "
     "record linkage and entity resolution; distributed processing concepts.",
     {"TEC-BIGDATA": 5, "TEC-PYTHON": 3, "STA-DATA-QUALITY": 4, "GOV-PRIVACY": 3}, _L, "Instructor-led", 4.4),

    ("IGOT-TE-218", "Data Engineering and ETL Pipelines", "NIC via iGOT Karmayogi", "igot",
     "Advanced", 24,
     "Designing ETL/ELT flows, orchestration and scheduling, data lakes and warehouses, versioning "
     "and monitoring of production data pipelines.",
     {"TEC-DATAENG": 5, "TEC-SQL": 3, "TEC-PYTHON": 3, "TEC-CLOUD": 3}, _L, "Blended", 4.3),

    ("IGOT-TE-219", "Virtual Lab: Hands-on Data Cleaning with pandas", "NIC via iGOT Karmayogi", "igot",
     "Foundation", 8,
     "Guided virtual laboratory: load a raw NSS-style extract, diagnose quality issues, apply edits "
     "and imputations, and produce a validated analysis file.",
     {"TEC-PYTHON": 3, "STA-DATA-QUALITY": 3}, _L, "Virtual Lab", 4.6),

    ("IGOT-TE-220", "Virtual Lab: Building a Statistical Dashboard", "NIC via iGOT Karmayogi", "igot",
     "Intermediate", 10,
     "Hands-on lab building an interactive dashboard over a survey dataset, including filters, "
     "drill-downs, accessibility checks and publication.",
     {"TEC-VIZ": 4, "TEC-PYTHON": 3, "STA-DISSEMINATION": 3}, _L, "Virtual Lab", 4.5),

    # ----------------------------------------------------------------- governance (iGOT)
    ("IGOT-GO-301", "Cyber Security Awareness for Government Officials", "CERT-In via iGOT Karmayogi", "igot",
     "Foundation", 8,
     "Recognising phishing and social engineering, password and device hygiene, safe handling of "
     "official data, and incident reporting under CERT-In directions.",
     {"GOV-CYBER": 3}, _LM, "Self-paced", 4.6),

    ("IGOT-GO-302", "Advanced Cyber Security and Incident Response", "CERT-In via iGOT Karmayogi", "igot",
     "Advanced", 22,
     "Threat modelling, secure configuration baselines, vulnerability management, logging and "
     "monitoring, and running an incident response process in a government office.",
     {"GOV-CYBER": 5, "TEC-CLOUD": 3, "GOV-GOVCLOUD": 3}, _L, "Instructor-led", 4.4),

    ("IGOT-GO-303", "Digital Personal Data Protection Act 2023 in Practice", "MeitY via iGOT Karmayogi", "igot",
     "Intermediate", 12,
     "DPDP Act obligations, lawful processing and consent, data fiduciary duties, breach "
     "notification, and reconciling DPDP with statistical confidentiality obligations.",
     {"GOV-PRIVACY": 4, "BEH-ETHICS": 3, "GOV-RECORDS": 2}, _LM, "Self-paced", 4.7),

    ("IGOT-GO-304", "Statistical Confidentiality and Disclosure Control", "MoSPI via iGOT Karmayogi", "igot",
     "Advanced", 14,
     "The Collection of Statistics Act, re-identification risk, k-anonymity and perturbation methods, "
     "and designing safe microdata release under legal obligations.",
     {"GOV-PRIVACY": 5, "STA-DISSEMINATION": 4, "BEH-ETHICS": 4}, _L, "Instructor-led", 4.3),

    ("IGOT-GO-305", "Digital Signatures, eSign and PKI", "CCA via iGOT Karmayogi", "igot",
     "Foundation", 6,
     "How PKI and certifying authorities work, obtaining and using DSC/eSign, legal validity under "
     "the IT Act, and applying signatures to official statistical releases.",
     {"GOV-ESIGN": 3, "GOV-CYBER": 2}, _LM, "Self-paced", 4.1),

    ("IGOT-GO-306", "MeghRaj: Government Cloud Policy and Adoption", "MeitY via iGOT Karmayogi", "igot",
     "Intermediate", 10,
     "GI Cloud (MeghRaj) policy, empanelled cloud service providers, STQC audit requirements, data "
     "localisation and the process of migrating a government application to cloud.",
     {"GOV-GOVCLOUD": 4, "TEC-CLOUD": 3, "GOV-PROCURE": 2}, _L, "Self-paced", 4.2),

    ("IGOT-GO-307", "Digital Public Infrastructure and India Stack", "MeitY via iGOT Karmayogi", "igot",
     "Intermediate", 12,
     "Aadhaar, UPI, DigiLocker, API Setu and Account Aggregator; the consent layer and Data "
     "Empowerment and Protection Architecture; DPI as a source of administrative data.",
     {"GOV-DPI": 4, "TEC-API": 3, "GOV-PRIVACY": 3}, _LM, "Self-paced", 4.6),

    ("IGOT-GO-308", "e-Governance Standards, IndEA and GIGW Compliance", "MeitY via iGOT Karmayogi", "igot",
     "Intermediate", 10,
     "MeitY technical standards, the IndEA enterprise architecture framework, GIGW accessibility "
     "guidelines and localisation requirements for government digital services.",
     {"GOV-EGOV": 4, "TEC-API": 2}, _L, "Self-paced", 4.0),

    ("IGOT-GO-309", "e-Office and Government Records Management", "DARPG via iGOT Karmayogi", "igot",
     "Foundation", 8,
     "e-Office file and receipt management, noting and drafting conventions, retention schedules, "
     "RTI handling and archival of statistical records.",
     {"GOV-RECORDS": 3, "BEH-COMMUNICATION": 2}, _LM, "Self-paced", 4.2),

    ("IGOT-GO-310", "IT Procurement, GeM and SLA Management", "DoE via iGOT Karmayogi", "igot",
     "Intermediate", 12,
     "GFR provisions for IT procurement, drafting RFPs for statistical systems, evaluating technical "
     "bids, GeM processes and designing enforceable service level agreements.",
     {"GOV-PROCURE": 4, "BEH-PROJECT": 3, "BEH-STAKEHOLDER": 2}, _L, "Self-paced", 4.1),

    # ---------------------------------------------------------------- behavioural (iGOT)
    ("IGOT-BE-401", "Karmayogi Foundations: Ethics and Public Service Values", "iGOT Karmayogi", "igot",
     "Foundation", 8,
     "Constitutional values in public service, the citizen-first mindset, conflict of interest, "
     "and the code of conduct for government servants.",
     {"BEH-ETHICS": 4, "BEH-DECISION": 2}, _LM, "Self-paced", 4.5),

    ("IGOT-BE-402", "Effective Communication and Report Writing", "iGOT Karmayogi", "igot",
     "Foundation", 10,
     "Structuring briefing notes, writing for senior officers, presenting statistical findings "
     "clearly, and handling questions from non-technical audiences.",
     {"BEH-COMMUNICATION": 4, "STA-DISSEMINATION": 2}, _LM, "Self-paced", 4.4),

    ("IGOT-BE-403", "Project Management for Government Programmes", "iGOT Karmayogi", "igot",
     "Intermediate", 16,
     "Planning survey rounds and IT projects, work breakdown, scheduling, risk registers, resource "
     "management and milestone tracking in a government context.",
     {"BEH-PROJECT": 4, "BEH-STAKEHOLDER": 3, "BEH-DECISION": 2}, _LM, "Blended", 4.5),

    ("IGOT-BE-404", "Leadership in the Public Sector", "LBSNAA via iGOT Karmayogi", "igot",
     "Advanced", 20,
     "Setting direction, building team capability, delegation and accountability, and leading "
     "through ambiguity in a public-service organisation.",
     {"BEH-LEADERSHIP": 4, "BEH-CHANGE": 3, "BEH-DECISION": 3}, _L, "Blended", 4.6),

    ("IGOT-BE-405", "Leading Digital Transformation and Change", "iGOT Karmayogi", "igot",
     "Advanced", 18,
     "Diagnosing readiness for change, managing resistance to new technology, stakeholder "
     "communication plans and sustaining adoption of modernised statistical processes.",
     {"BEH-CHANGE": 5, "BEH-LEADERSHIP": 4, "BEH-STAKEHOLDER": 3}, _L, "Instructor-led", 4.4),

    ("IGOT-BE-406", "Evidence-Based Decision Making for Policy", "iGOT Karmayogi", "igot",
     "Intermediate", 12,
     "Framing policy questions, weighing evidence under uncertainty, avoiding common analytical "
     "fallacies and translating statistical findings into policy options.",
     {"BEH-DECISION": 4, "STA-DISSEMINATION": 3, "BEH-COMMUNICATION": 3}, _L, "Self-paced", 4.5),

    ("IGOT-BE-407", "Stakeholder and Inter-Agency Coordination", "iGOT Karmayogi", "igot",
     "Intermediate", 10,
     "Coordinating with line ministries, State Directorates and international agencies; negotiation, "
     "consensus building and managing competing data-user demands.",
     {"BEH-STAKEHOLDER": 4, "BEH-COMMUNICATION": 3}, _L, "Self-paced", 4.2),

    ("IGOT-BE-408", "Training of Trainers (ToT) for Statistical Capacity Building", "NSSTA via iGOT", "igot",
     "Advanced", 24,
     "Instructional design for adult learners, curriculum construction, facilitation skills, "
     "assessment design and evaluating training effectiveness.",
     {"BEH-TRAINING": 5, "BEH-COMMUNICATION": 4, "BEH-CHANGE": 3}, _L, "Instructor-led", 4.7),

    ("IGOT-BE-409", "Structured Problem Solving and Process Innovation", "iGOT Karmayogi", "igot",
     "Intermediate", 10,
     "Root-cause analysis, structured problem decomposition, design thinking basics and running "
     "small process improvements in a statistical office.",
     {"BEH-PROBLEM": 4, "BEH-CHANGE": 2}, _LM, "Self-paced", 4.3),

    ("IGOT-BE-410", "Collaborative Working and Constructive Feedback", "iGOT Karmayogi", "igot",
     "Foundation", 6,
     "Working across teams and hierarchies, sharing knowledge, giving and receiving feedback, "
     "and inclusive team practices.",
     {"BEH-TEAM": 3, "BEH-COMMUNICATION": 2}, _LM, "Self-paced", 4.1),

    # ------------------------------------------------------------- NSSTA TPAC programmes
    ("TPAC-01", "Induction Training Programme for Junior Statistical Officers", "NSSTA (TPAC)", "nssta_tpac",
     "Foundation", 120,
     "Six-week residential induction covering the Indian Statistical System, survey methodology, "
     "field operations, data processing and office procedure. TPAC-mandated for new JSOs.",
     {"STA-SURVEY-DESIGN": 3, "STA-SAMPLING": 3, "STA-DATA-QUALITY": 3,
      "BEH-ETHICS": 3, "GOV-RECORDS": 2, "TEC-SQL": 2}, _L, "Residential", 4.5),

    ("TPAC-02", "Refresher Course on Sampling Methods and Estimation", "NSSTA (TPAC)", "nssta_tpac",
     "Intermediate", 40,
     "One-week refresher on sampling designs used in NSS rounds, estimation procedures, raising "
     "factors and variance computation, with hands-on estimation exercises.",
     {"STA-SAMPLING": 4, "TEC-R": 3, "STA-SURVEY-DESIGN": 3}, _L, "Residential", 4.6),

    ("TPAC-03", "Workshop on National Accounts for State Officers", "NSSTA (TPAC)", "nssta_tpac",
     "Advanced", 40,
     "State-level GSDP/GSVA estimation, alignment with national methodology, data source management "
     "and handling of base-year revisions in State Directorates.",
     {"STA-NATIONAL-ACCOUNTS": 4, "STA-DATA-QUALITY": 3, "BEH-STAKEHOLDER": 3}, _L, "Residential", 4.3),

    ("TPAC-04", "Programme on Data Science for Official Statistics", "NSSTA (TPAC)", "nssta_tpac",
     "Advanced", 80,
     "Two-week intensive on Python, machine learning, alternative data sources and automation "
     "applied to statistical production, with a capstone project on a real dataset.",
     {"TEC-PYTHON": 4, "TEC-ML": 4, "TEC-BIGDATA": 3, "STA-DATA-QUALITY": 3}, _L, "Residential", 4.7),

    ("TPAC-05", "Geospatial Techniques for Statistical Applications", "NSSTA (TPAC)", "nssta_tpac",
     "Intermediate", 40,
     "One-week programme on GIS fundamentals, geo-tagging of sampling units, spatial data "
     "integration and mapping of statistical indicators.",
     {"TEC-GIS": 4, "TEC-VIZ": 3, "STA-AGRI": 2}, _L, "Residential", 4.4),

    ("TPAC-06", "Capacity Building on SDG Monitoring for State Statistical Systems", "NSSTA (TPAC)",
     "nssta_tpac", "Intermediate", 30,
     "NIF indicator computation, data gap identification, disaggregation, and building State "
     "Indicator Frameworks aligned to the national framework.",
     {"STA-SDG": 4, "STA-METADATA": 3, "BEH-STAKEHOLDER": 3, "TEC-OPENDATA": 3}, _L, "Blended", 4.5),

    ("TPAC-07", "Training Programme on Price Statistics and Index Numbers", "NSSTA (TPAC)", "nssta_tpac",
     "Intermediate", 30,
     "Price collection discipline, index compilation, weight revision, quality adjustment, and "
     "quality control of price data submitted by field offices.",
     {"STA-PRICE": 4, "STA-DATA-QUALITY": 3}, _L, "Residential", 4.2),

    ("TPAC-08", "Executive Programme on Statistical Leadership and Modernisation", "NSSTA (TPAC)",
     "nssta_tpac", "Advanced", 40,
     "For Directors and above: leading statistical modernisation, workforce planning, technology "
     "strategy, international engagement and organisational change.",
     {"BEH-LEADERSHIP": 5, "BEH-CHANGE": 5, "BEH-STAKEHOLDER": 4, "TEC-BIGDATA": 3}, ["English"],
     "Residential", 4.6),

    ("TPAC-09", "Programme on Data Quality Assurance and NQAF Implementation", "NSSTA (TPAC)",
     "nssta_tpac", "Advanced", 40,
     "Implementing the National Quality Assurance Framework: self-assessment, quality indicators, "
     "process documentation under GSBPM and preparation of quality reports.",
     {"STA-DATA-QUALITY": 5, "STA-METADATA": 4, "BEH-PROJECT": 3}, _L, "Residential", 4.4),

    ("TPAC-10", "Workshop on Survey Digitisation and CAPI Deployment", "NSSTA (TPAC)", "nssta_tpac",
     "Intermediate", 30,
     "Designing CAPI instruments, validation rules, offline synchronisation, device management, "
     "field monitoring dashboards and paradata-based quality control.",
     {"STA-SURVEY-DESIGN": 4, "STA-CENSUS": 3, "TEC-API": 3, "GOV-CYBER": 3}, _L, "Blended", 4.5),

    ("TPAC-11", "Cyber Security and Data Protection for Statistical Offices", "NSSTA (TPAC)",
     "nssta_tpac", "Intermediate", 24,
     "Threat landscape for statistical assets, secure field device handling, DPDP obligations, "
     "confidentiality of respondent data and incident response drills.",
     {"GOV-CYBER": 4, "GOV-PRIVACY": 4, "BEH-ETHICS": 3}, _L, "Blended", 4.3),

    ("TPAC-12", "Training of Trainers for the Statistical Training Network", "NSSTA (TPAC)",
     "nssta_tpac", "Advanced", 60,
     "Prepares subject experts to deliver NSSTA curricula: instructional design, session planning, "
     "assessment construction and learner evaluation.",
     {"BEH-TRAINING": 5, "BEH-COMMUNICATION": 4}, _L, "Residential", 4.7),

    ("TPAC-13", "Programme on Cloud and Modern IT Infrastructure for Statistical Systems", "NSSTA (TPAC)",
     "nssta_tpac", "Intermediate", 30,
     "Cloud adoption for statistical workloads, MeghRaj empanelment, containerised deployment, "
     "cost management and security posture for hosted statistical applications.",
     {"TEC-CLOUD": 4, "GOV-GOVCLOUD": 4, "GOV-CYBER": 3, "GOV-PROCURE": 2}, _L, "Blended", 4.2),

    ("TPAC-14", "Workshop on Metadata, SDMX and Statistical Interoperability", "NSSTA (TPAC)",
     "nssta_tpac", "Advanced", 30,
     "Hands-on SDMX artefact creation, DSD design, code list governance and publishing "
     "machine-readable metadata for national data assets.",
     {"STA-METADATA": 5, "TEC-API": 3, "TEC-OPENDATA": 4}, _L, "Residential", 4.4),

    ("TPAC-15", "Communication and Data Storytelling for Statistical Officers", "NSSTA (TPAC)",
     "nssta_tpac", "Intermediate", 24,
     "Turning statistical outputs into clear narratives for policymakers, press and citizens; "
     "visual communication, press note drafting and media handling.",
     {"BEH-COMMUNICATION": 4, "STA-DISSEMINATION": 4, "TEC-VIZ": 3}, _LM, "Blended", 4.5),
]


def _expand(t):
    (cid, title, provider, source, level, hours, desc, comps, langs, modality, rating) = t
    return {
        "id": cid,
        "title": title,
        "provider": provider,
        "source": source,
        "source_label": "iGOT Karmayogi" if source == "igot" else "NSSTA TPAC Calendar",
        "level": level,
        "duration_hours": hours,
        "description": desc,
        "competencies": comps,
        "languages": langs,
        "modality": modality,
        "rating": rating,
        "url": (f"https://igotkarmayogi.gov.in/course/{cid}" if source == "igot"
                else f"https://mospi.gov.in/nssta/tpac/{cid}"),
    }


COURSES = [_expand(t) for t in _RAW]
COURSE_BY_ID = {c["id"]: c for c in COURSES}

LEVEL_ORDER = {"Foundation": 1, "Intermediate": 2, "Advanced": 3}


def course_text(course):
    """Text used to build the semantic index for a course."""
    comp_names = " ".join(c.replace("-", " ") for c in course["competencies"])
    return (f"{course['title']}. {course['description']} "
            f"{comp_names} {course['level']} {course['modality']} {course['provider']}")
