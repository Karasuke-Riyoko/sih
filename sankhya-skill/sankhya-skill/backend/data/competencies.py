"""
Competency Framework for India's Official Statistical System.

Structured after the National Competency Framework for Official Statistics
(aligned to iGOT Karmayogi's Behavioural / Functional / Domain taxonomy) and the
UN Generic Statistician Competency Framework.

Proficiency scale (0-5):
  0  None            - no exposure
  1  Awareness       - knows the concept exists, can define it
  2  Working         - performs routine tasks under supervision
  3  Practitioner    - performs independently, handles standard exceptions
  4  Advanced        - designs solutions, resolves non-standard problems, reviews others
  5  Expert          - sets standards, trains others, represents India in fora
"""

PROFICIENCY_LEVELS = {
    0: {"label": "None", "descriptor": "No exposure to this competency."},
    1: {"label": "Awareness", "descriptor": "Understands core concepts and terminology."},
    2: {"label": "Working", "descriptor": "Performs routine tasks with supervision."},
    3: {"label": "Practitioner", "descriptor": "Works independently on standard problems."},
    4: {"label": "Advanced", "descriptor": "Designs solutions and reviews the work of others."},
    5: {"label": "Expert", "descriptor": "Sets standards, trains others, national-level authority."},
}

DOMAINS = {
    "statistical": {
        "name": "Statistical Competencies",
        "short": "Statistical",
        "colour": "#1e6091",
        "description": "Core subject-matter competencies of official statistics production.",
    },
    "technical": {
        "name": "Technical Competencies",
        "short": "Technical",
        "colour": "#168aad",
        "description": "Tools, programming, analytics and emerging-technology skills.",
    },
    "governance": {
        "name": "Digital Governance",
        "short": "Governance",
        "colour": "#b5651d",
        "description": "Cyber security, privacy, and digital public infrastructure in government.",
    },
    "behavioural": {
        "name": "Behavioural & Managerial",
        "short": "Behavioural",
        "colour": "#6a4c93",
        "description": "Leadership, communication and managerial effectiveness.",
    },
}

# id, name, domain, description, keywords (drive semantic matching + NLP inference)
COMPETENCIES = [
    # ------------------------------------------------------------------ statistical
    {
        "id": "STA-SURVEY-DESIGN",
        "name": "Survey Design & Questionnaire Development",
        "domain": "statistical",
        "description": "Designing household and establishment surveys, schedule/questionnaire construction, "
                       "pre-testing, pilot studies, response-error control and field protocol design.",
        "keywords": "survey design questionnaire schedule instrument pilot pretest field protocol "
                    "household survey establishment survey NSS schedule canvassing respondent burden",
        "emerging": False,
    },
    {
        "id": "STA-SAMPLING",
        "name": "Sampling Theory & Estimation",
        "domain": "statistical",
        "description": "Probability sampling designs, stratification, multi-stage and cluster sampling, "
                       "sampling frames, weight construction, variance estimation and non-response adjustment.",
        "keywords": "sampling stratified cluster multistage systematic PPS probability proportional to size "
                    "sample frame design weight raising factor variance estimation bootstrap non-response",
        "emerging": False,
    },
    {
        "id": "STA-NATIONAL-ACCOUNTS",
        "name": "National Accounts Statistics",
        "domain": "statistical",
        "description": "Compilation of GDP/GVA under SNA 2008, supply-use tables, input-output framework, "
                       "back-series estimation, base-year revision and sectoral value addition.",
        "keywords": "national accounts SNA GDP GVA gross value added supply use table input output "
                    "base year revision NAS deflator sectoral estimate capital formation",
        "emerging": False,
    },
    {
        "id": "STA-PRICE",
        "name": "Price Statistics & Index Numbers",
        "domain": "statistical",
        "description": "CPI, WPI, IIP deflators, index number theory, Laspeyres/Paasche/Fisher formulae, "
                       "price collection protocols, quality adjustment and base revision.",
        "keywords": "price statistics CPI consumer price index WPI wholesale inflation Laspeyres Paasche "
                    "Fisher chain index base revision quality adjustment hedonic price collection",
        "emerging": False,
    },
    {
        "id": "STA-LABOUR",
        "name": "Labour & Employment Statistics",
        "domain": "statistical",
        "description": "PLFS methodology, labour force concepts (LFPR, WPR, UR), ICLS standards, "
                       "informal sector measurement and current weekly/usual status estimation.",
        "keywords": "labour statistics PLFS periodic labour force survey employment unemployment LFPR WPR "
                    "usual status current weekly status ICLS informal sector wages workforce",
        "emerging": False,
    },
    {
        "id": "STA-AGRI",
        "name": "Agricultural Statistics",
        "domain": "statistical",
        "description": "Crop area and yield estimation, general crop estimation surveys, crop cutting "
                       "experiments, land use statistics and agricultural census methodology.",
        "keywords": "agricultural statistics crop area yield estimation crop cutting experiment GCES "
                    "land use livestock census agriculture production horticulture remote sensing crop",
        "emerging": False,
    },
    {
        "id": "STA-INDUSTRIAL",
        "name": "Industrial Statistics",
        "domain": "statistical",
        "description": "Annual Survey of Industries, Index of Industrial Production, business registers, "
                       "NIC classification and MSME/unincorporated enterprise statistics.",
        "keywords": "industrial statistics ASI annual survey of industries IIP index industrial production "
                    "business register NIC classification factory manufacturing MSME enterprise survey",
        "emerging": False,
    },
    {
        "id": "STA-SDG",
        "name": "SDG Indicator Framework",
        "domain": "statistical",
        "description": "National Indicator Framework, SDG global indicator tiers, data gaps, "
                       "disaggregation requirements and VNR reporting.",
        "keywords": "SDG sustainable development goals national indicator framework NIF global indicator "
                    "tier classification disaggregation leave no one behind VNR 2030 agenda monitoring",
        "emerging": False,
    },
    {
        "id": "STA-METADATA",
        "name": "Metadata & Statistical Standards",
        "domain": "statistical",
        "description": "SDMX, DDI, GSBPM, GSIM, classification standards (NIC/NCO/NPCMS) and "
                       "documentation of statistical processes.",
        "keywords": "metadata SDMX DDI GSBPM GSIM statistical standard classification NIC NCO NPCMS "
                    "data documentation initiative code list registry harmonisation interoperable metadata",
        "emerging": False,
    },
    {
        "id": "STA-DATA-QUALITY",
        "name": "Data Quality Assurance Frameworks",
        "domain": "statistical",
        "description": "NQAF, editing and imputation, outlier detection, coherence and comparability "
                       "assessment, quality reports and error profiling.",
        "keywords": "data quality NQAF quality assurance framework editing imputation validation outlier "
                    "coherence comparability accuracy timeliness quality report error profile audit",
        "emerging": False,
    },
    {
        "id": "STA-CENSUS",
        "name": "Census & Large-Scale Operations",
        "domain": "statistical",
        "description": "Census planning, enumeration block management, field supervision at scale, "
                       "CAPI deployment and large operation logistics.",
        "keywords": "census enumeration block house listing field supervision large scale operation CAPI "
                    "computer assisted personal interview enumerator training logistics coverage error",
        "emerging": False,
    },
    {
        "id": "STA-TIMESERIES",
        "name": "Time Series & Forecasting",
        "domain": "statistical",
        "description": "Seasonal adjustment (X-13ARIMA-SEATS), trend-cycle decomposition, ARIMA/VAR "
                       "modelling, nowcasting and leading indicator construction.",
        "keywords": "time series forecasting ARIMA SARIMA VAR seasonal adjustment X-13 SEATS trend cycle "
                    "decomposition nowcasting leading indicator stationarity cointegration econometric",
        "emerging": False,
    },
    {
        "id": "STA-DISSEMINATION",
        "name": "Statistical Dissemination & Data Storytelling",
        "domain": "statistical",
        "description": "Release calendars, press notes, microdata release policy, anonymisation for "
                       "public use files and communicating uncertainty to non-technical users.",
        "keywords": "dissemination release calendar press note microdata public use file anonymisation "
                    "statistical disclosure control data storytelling communicating uncertainty user needs",
        "emerging": False,
    },

    # ------------------------------------------------------------------- technical
    {
        "id": "TEC-PYTHON",
        "name": "Python for Data Analysis",
        "domain": "technical",
        "description": "Python programming, pandas/numpy, scripted data pipelines, reproducible analysis "
                       "and automation of statistical processing.",
        "keywords": "python pandas numpy scipy jupyter notebook scripting automation programming "
                    "data wrangling reproducible analysis virtualenv package matplotlib seaborn",
        "emerging": False,
    },
    {
        "id": "TEC-R",
        "name": "R & Statistical Computing",
        "domain": "technical",
        "description": "R programming, tidyverse, survey package for complex-design estimation, "
                       "R Markdown reporting and statistical package development.",
        "keywords": "R programming tidyverse dplyr ggplot2 survey package complex design estimation "
                    "R markdown shiny statistical computing CRAN reproducible report",
        "emerging": False,
    },
    {
        "id": "TEC-SQL",
        "name": "SQL & Database Management",
        "domain": "technical",
        "description": "Relational modelling, SQL querying and optimisation, data warehousing concepts "
                       "and management of statistical databases.",
        "keywords": "SQL database relational query join index optimisation postgres mysql oracle "
                    "data warehouse schema normalisation stored procedure OLAP transaction",
        "emerging": False,
    },
    {
        "id": "TEC-STATA",
        "name": "Stata",
        "domain": "technical",
        "description": "Stata do-files, survey estimation commands (svyset), panel data handling "
                       "and reproducible workflow in Stata.",
        "keywords": "stata do file svyset survey estimation panel data xtreg ado program macro "
                    "econometrics stata workflow",
        "emerging": False,
    },
    {
        "id": "TEC-SPSS",
        "name": "SPSS",
        "domain": "technical",
        "description": "SPSS syntax, complex samples module, data preparation and standard "
                       "statistical procedures in SPSS.",
        "keywords": "SPSS syntax complex samples module crosstab descriptive statistics data preparation "
                    "recode compute statistical procedure",
        "emerging": False,
    },
    {
        "id": "TEC-SAS",
        "name": "SAS",
        "domain": "technical",
        "description": "SAS DATA step, PROC SURVEYMEANS/SURVEYFREQ, macro programming and "
                       "large-dataset processing in SAS.",
        "keywords": "SAS data step proc surveymeans surveyfreq macro programming SAS enterprise guide "
                    "large dataset processing sas dataset",
        "emerging": False,
    },
    {
        "id": "TEC-GIS",
        "name": "GIS & Geospatial Analysis",
        "domain": "technical",
        "description": "QGIS/ArcGIS, spatial joins, geocoding of frames, thematic mapping, "
                       "small-area geospatial analysis and satellite data use in statistics.",
        "keywords": "GIS geospatial QGIS ArcGIS shapefile spatial join geocoding thematic map choropleth "
                    "coordinate reference system remote sensing satellite imagery geo tagging spatial analysis",
        "emerging": False,
    },
    {
        "id": "TEC-VIZ",
        "name": "Data Visualization & Dashboards",
        "domain": "technical",
        "description": "Visual grammar, dashboard design, Power BI/Tableau/Superset, accessible "
                       "chart design and interactive public data portals.",
        "keywords": "data visualization dashboard power bi tableau superset metabase chart graph "
                    "interactive visual analytics accessibility colour blind design storytelling plot",
        "emerging": False,
    },
    {
        "id": "TEC-ML",
        "name": "Machine Learning & AI",
        "domain": "technical",
        "description": "Supervised/unsupervised learning, model validation, ML for editing and imputation, "
                       "NLP for coding of open responses, and responsible AI in official statistics.",
        "keywords": "machine learning artificial intelligence AI ML supervised unsupervised classification "
                    "regression clustering neural network deep learning NLP natural language processing "
                    "model validation overfitting feature engineering LLM large language model responsible AI",
        "emerging": True,
    },
    {
        "id": "TEC-CLOUD",
        "name": "Cloud Computing",
        "domain": "technical",
        "description": "Cloud service models, containerisation, scalable compute for statistical "
                       "processing and cost-aware architecture on government cloud.",
        "keywords": "cloud computing IaaS PaaS SaaS container docker kubernetes virtual machine "
                    "scalability elastic compute storage bucket serverless cloud architecture devops",
        "emerging": True,
    },
    {
        "id": "TEC-API",
        "name": "APIs & System Integration",
        "domain": "technical",
        "description": "REST API design and consumption, authentication, integration with NDAP/iGOT/"
                       "line-ministry systems and machine-readable data exchange.",
        "keywords": "API REST endpoint JSON integration webhook authentication OAuth token "
                    "interoperability data exchange machine readable microservice swagger openapi",
        "emerging": False,
    },
    {
        "id": "TEC-OPENDATA",
        "name": "Open Data & Interoperability",
        "domain": "technical",
        "description": "NDSAP compliance, data.gov.in and NDAP publishing, FAIR principles, "
                       "licensing and open standards for public data.",
        "keywords": "open data NDSAP data.gov.in NDAP FAIR principles findable accessible interoperable "
                    "reusable licensing open standard catalogue data portal publishing",
        "emerging": False,
    },
    {
        "id": "TEC-BIGDATA",
        "name": "Big Data & Alternative Data Sources",
        "domain": "technical",
        "description": "Administrative data integration, scanner and web-scraped data, mobile/satellite "
                       "data, record linkage at scale and distributed processing.",
        "keywords": "big data alternative data source administrative data record linkage entity resolution "
                    "web scraping scanner data mobile phone data satellite spark hadoop distributed processing",
        "emerging": True,
    },
    {
        "id": "TEC-DATAENG",
        "name": "Data Engineering & ETL",
        "domain": "technical",
        "description": "Pipeline orchestration, ETL/ELT design, data lakes, versioning and "
                       "production-grade automation of recurring statistical processes.",
        "keywords": "data engineering ETL ELT pipeline orchestration airflow data lake warehouse "
                    "ingestion transformation scheduling versioning automation production workflow",
        "emerging": True,
    },

    # ------------------------------------------------------------------ governance
    {
        "id": "GOV-CYBER",
        "name": "Cyber Security",
        "domain": "governance",
        "description": "CERT-In guidelines, threat awareness, secure configuration, incident response "
                       "and protection of statistical assets and field devices.",
        "keywords": "cyber security CERT-In threat phishing malware ransomware incident response "
                    "secure configuration vulnerability patch access control encryption firewall audit",
        "emerging": False,
    },
    {
        "id": "GOV-PRIVACY",
        "name": "Data Privacy & DPDP Compliance",
        "domain": "governance",
        "description": "Digital Personal Data Protection Act 2023, purpose limitation, consent, "
                       "statistical confidentiality under the Collection of Statistics Act.",
        "keywords": "data privacy DPDP digital personal data protection act consent purpose limitation "
                    "data fiduciary principal confidentiality collection of statistics act anonymisation PII",
        "emerging": True,
    },
    {
        "id": "GOV-ESIGN",
        "name": "Digital Signatures & PKI",
        "domain": "governance",
        "description": "DSC/eSign, PKI trust chains, certifying authorities and legally valid "
                       "electronic authentication of statistical releases.",
        "keywords": "digital signature DSC eSign PKI public key infrastructure certifying authority "
                    "certificate trust chain electronic authentication IT Act non repudiation",
        "emerging": False,
    },
    {
        "id": "GOV-GOVCLOUD",
        "name": "Government Cloud (MeghRaj)",
        "domain": "governance",
        "description": "GI Cloud/MeghRaj policy, empanelled service providers, data localisation "
                       "and hosting of government statistical systems.",
        "keywords": "MeghRaj GI cloud government cloud empanelled cloud service provider NIC cloud "
                    "data localisation hosting policy government data centre STQC audit",
        "emerging": False,
    },
    {
        "id": "GOV-DPI",
        "name": "Digital Public Infrastructure",
        "domain": "governance",
        "description": "Aadhaar, UPI, DigiLocker, API Setu, Account Aggregator and use of DPI "
                       "rails as data sources and delivery channels.",
        "keywords": "digital public infrastructure DPI Aadhaar UPI DigiLocker API Setu account aggregator "
                    "India stack consent layer identity payments data empowerment protection architecture",
        "emerging": True,
    },
    {
        "id": "GOV-EGOV",
        "name": "e-Governance Standards & Policy",
        "domain": "governance",
        "description": "MeitY standards, IndEA architecture, accessibility (GIGW), localisation "
                       "and policy frameworks governing government digital systems.",
        "keywords": "e-governance MeitY IndEA enterprise architecture GIGW guidelines for indian government "
                    "websites accessibility localisation standard policy framework digital india",
        "emerging": False,
    },
    {
        "id": "GOV-RECORDS",
        "name": "Records & Information Management",
        "domain": "governance",
        "description": "e-Office, file management, retention schedules, RTI handling and "
                       "archival of statistical records.",
        "keywords": "records management e-office file retention schedule archival RTI right to information "
                    "documentation noting drafting record keeping information management",
        "emerging": False,
    },
    {
        "id": "GOV-PROCURE",
        "name": "IT Procurement & Vendor Governance",
        "domain": "governance",
        "description": "GeM procurement, RFP drafting for statistical systems, SLA design and "
                       "management of technology vendors.",
        "keywords": "procurement GeM government e marketplace RFP tender SLA service level agreement "
                    "vendor management contract evaluation GFR bid technical specification",
        "emerging": False,
    },

    # ----------------------------------------------------------------- behavioural
    {
        "id": "BEH-LEADERSHIP",
        "name": "Leadership",
        "domain": "behavioural",
        "description": "Setting direction, building capability in teams, leading by example "
                       "and driving performance in a public-service context.",
        "keywords": "leadership vision direction motivating team building capability delegation "
                    "accountability inspiring public service values leading people influence",
        "emerging": False,
    },
    {
        "id": "BEH-COMMUNICATION",
        "name": "Communication",
        "domain": "behavioural",
        "description": "Written and oral communication, briefing senior officers, presenting "
                       "statistical findings and stakeholder correspondence.",
        "keywords": "communication written oral presentation briefing note report writing public speaking "
                    "listening clarity persuasion drafting correspondence articulation",
        "emerging": False,
    },
    {
        "id": "BEH-PROJECT",
        "name": "Project Management",
        "domain": "behavioural",
        "description": "Planning and executing survey rounds and IT projects, risk management, "
                       "resourcing and milestone tracking.",
        "keywords": "project management planning scheduling milestone risk management resource allocation "
                    "gantt agile scrum monitoring deliverable scope budget stakeholder tracking",
        "emerging": False,
    },
    {
        "id": "BEH-ETHICS",
        "name": "Ethics & Professional Integrity",
        "domain": "behavioural",
        "description": "Fundamental Principles of Official Statistics, professional independence, "
                       "conflict of interest and ethical use of data.",
        "keywords": "ethics integrity fundamental principles official statistics professional independence "
                    "impartiality conflict of interest code of conduct transparency accountability trust",
        "emerging": False,
    },
    {
        "id": "BEH-DECISION",
        "name": "Evidence-Based Decision Making",
        "domain": "behavioural",
        "description": "Analytical reasoning, weighing evidence under uncertainty, and translating "
                       "statistical findings into policy options.",
        "keywords": "decision making evidence based analytical reasoning judgement uncertainty trade off "
                    "policy option problem framing critical thinking prioritisation data driven",
        "emerging": False,
    },
    {
        "id": "BEH-CHANGE",
        "name": "Change Management",
        "domain": "behavioural",
        "description": "Leading technology adoption, managing resistance, modernisation of "
                       "statistical processes and organisational transitions.",
        "keywords": "change management adoption resistance transformation modernisation transition "
                    "stakeholder buy in communication plan culture change digital transformation",
        "emerging": False,
    },
    {
        "id": "BEH-STAKEHOLDER",
        "name": "Stakeholder & Inter-Agency Coordination",
        "domain": "behavioural",
        "description": "Coordination with line ministries, states, international agencies and "
                       "data users; negotiation and consensus building.",
        "keywords": "stakeholder management coordination inter agency line ministry state directorate "
                    "international agency negotiation consensus building user engagement collaboration",
        "emerging": False,
    },
    {
        "id": "BEH-TEAM",
        "name": "Team Collaboration",
        "domain": "behavioural",
        "description": "Working effectively across teams and hierarchies, knowledge sharing "
                       "and constructive feedback.",
        "keywords": "teamwork collaboration cooperation knowledge sharing feedback interpersonal "
                    "cross functional peer support inclusive working together",
        "emerging": False,
    },
    {
        "id": "BEH-TRAINING",
        "name": "Training & Mentoring",
        "domain": "behavioural",
        "description": "Designing and delivering training, mentoring junior officers and "
                       "building institutional knowledge.",
        "keywords": "training mentoring coaching facilitation instructional design curriculum "
                    "capacity building knowledge transfer trainer of trainers ToT assessment design",
        "emerging": False,
    },
    {
        "id": "BEH-PROBLEM",
        "name": "Problem Solving & Innovation",
        "domain": "behavioural",
        "description": "Structured problem solving, root-cause analysis and applying novel "
                       "approaches to statistical and operational challenges.",
        "keywords": "problem solving innovation root cause analysis structured thinking creativity "
                    "process improvement design thinking troubleshooting solution ideation",
        "emerging": False,
    },
]

COMPETENCY_BY_ID = {c["id"]: c for c in COMPETENCIES}


def competencies_in_domain(domain_id):
    return [c for c in COMPETENCIES if c["domain"] == domain_id]


def competency_text(comp):
    """Concatenated text used to build the semantic index."""
    return f"{comp['name']}. {comp['description']} {comp['keywords']}"


EMERGING_COMPETENCIES = [c["id"] for c in COMPETENCIES if c.get("emerging")]
