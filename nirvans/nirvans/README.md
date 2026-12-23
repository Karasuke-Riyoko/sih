# Nirvans

**AI-enabled Skill Intelligence & Learning Platform for India's Official Statistical System**

Competency assessment, automated skill-gap analysis, personalised learning pathways from
iGOT Karmayogi and the NSSTA TPAC calendar, an AI assessment engine that writes MCQs from
any uploaded document, and predictive workforce analytics for administrators.

---

## Run it

```bash
pip install -r requirements.txt
python run.py
```

Then open the URL it prints — **http://localhost:5000**, or the next free port if
5000 is taken (macOS gives 5000 to AirPlay Receiver; `run.py` steps around it automatically).

| Role | Login | Password |
|---|---|---|
| Learner — Senior Statistical Officer | `learner@mospi.gov.in` | `learner123` |
| Administrator — Director (Statistics) | `admin@mospi.gov.in` | `admin123` |

The database seeds itself with 72 synthetic officials on first run. `python run.py --reseed`
rebuilds it. `python -m unittest discover -s tests -v` runs the 70-test suite.

**Three dependencies: Flask, scikit-learn, numpy.** No Node, no npm, no build step, no CDN,
no database server, no API key, and no internet connection required at run time. That is a
deliberate design decision, not a limitation — see *Why it runs offline* below.

---

## What it does

### 1. Automatic competency profiling
Builds a complete competency profile for every official across a **46-competency framework**
in four domains — Statistical, Technical, Digital Governance, Behavioural & Managerial —
from the data the department already holds: designation, department, job role, current
assignment, educational qualifications, years of service, and previous trainings.

Six evidence sources are fused, weighted by trustworthiness:

```
tenure inference  <  self-assessment  <  qualification  <  assignment  <  training  <  assessment
```

Every inferred level carries a **confidence score and an evidence trail** the officer can
open and interrogate. A competency score an officer cannot question is a score no officer
will trust.

Two modelling decisions worth pointing at:

- **Training decays.** A Python course from 2016 counts for less than one from 2025, and
  technical skills decay faster (4-year half-life) than statistical ones (8 years).
- **Not everything is absorbed by tenure.** An officer genuinely picks up survey methodology
  by running surveys — but nobody learns cloud architecture by sitting in the chair another
  year. Emerging-technology competencies are modelled at 45% tenure-absorption against 100%
  for statistical ones. This is why the platform surfaces honest AI/cloud/privacy gaps in
  senior officers instead of papering them over with seniority.

### 2. Automated skill-gap analysis
Compares the profile against three targets at once: the **current role**, the **next role on
the career ladder**, and the **division's declared strategic priorities**. Gaps are ranked by

```
priority = shortfall × criticality + division-priority bonus + emerging-tech bonus
           + promotion-readiness weight + (1 − confidence) penalty
```

so a 1-level shortfall on a mission-critical competency outranks a 2-level shortfall on a
peripheral one — and a competency we are *unsure* about is pushed up, because the right
response to uncertainty is to assess.

Outputs role readiness %, promotion readiness %, severity bands, and a per-domain breakdown.

### 3. Personalised learning pathways
Two deliberately separated stages.

**Stage 1 — scoring.** A hybrid score per course:

| Component | Weight | What it contributes |
|---|---|---|
| Competency coverage | 0.46 | How much open, prioritised gap the course actually closes |
| Semantic relevance | 0.16 | Cosine similarity to a gap-weighted query — catches relevant courses whose competency tags are incomplete |
| Level fit | 0.13 | A Foundation course is wasted on a practitioner, an Advanced one on a beginner |
| Division priority | 0.09 | Organisational steer |
| Collaborative signal | 0.07 | What officers in the same role actually completed |
| Catalogue quality | 0.05 | Rating |
| Emerging technology | 0.04 | Capacity-building mandate |

**Stage 2 — path construction.** Greedy **submodular selection against a decaying residual
gap vector**: after a course enters the path, the gaps it closes shrink, so the next pick is
chosen for *marginal gain per learning hour*. This is what stops the system recommending
four Python courses to the same person — the classic failure mode of naive similarity
ranking. Selected courses are then sequenced Foundation → Intermediate → Advanced, costed in
hours and weeks, and the resulting **projected readiness uplift** is computed.

Every recommendation carries a plain-English justification. Nothing is a black box.

### 4. AI Intelligent Assessment Engine
Generates objective questions, quizzes, instant evaluation and personalised feedback from
**uploaded learning material** — `.docx`, `.pptx`, `.pdf`, `.txt`, `.md`, `.html`, `.csv`,
or pasted text. DOCX and PPTX are parsed with the standard library alone (they are OOXML
zips), so there is no document-parsing dependency to install.

The local NLP pipeline:

1. Text extraction and sentence segmentation with abbreviation handling
2. Informativeness scoring (definitional cues, numerics, key-phrase density, anaphora penalty)
3. Key-phrase mining by TF-IDF over the document's own sentences
4. Question construction by three strategies — **cloze**, **definitional**, **numeric** —
   with a type quota so a definition-heavy document doesn't yield ten identical question forms
5. **Distractor selection from a mid-similarity band**: phrases related enough to be
   plausible, far enough to be unambiguously wrong. Rejects non-nominal phrases,
   substring overlaps, and options sharing ≥60% of the answer's words
6. Explanations grounded in the exact source sentence
7. Difficulty and Bloom-level tagging, plus competency mapping via the shared semantic index

Results are graded instantly with per-question explanations, per-difficulty and
per-competency breakdowns, and narrative feedback — and **the measured competency scores are
written back into the officer's profile**, which re-ranks their learning path. That closed
loop is the whole point: the platform gets more accurate as the officer uses it.

### 5. Virtual learning assistant
Retrieval-augmented and grounded in the officer's *own* data — their gaps, their path, their
enrolments — so "what should I do next?" gets a specific answer. Intent classification plus
templated natural-language generation locally; with an LLM configured, the same retrieved
context is handed to the model. **The assistant never answers from model memory alone**,
which is the guard against hallucinated course names — fatal in a government training system.

### 6. Administrator analytics and predictive workforce intelligence
Organisation-wide competency distribution, division × domain heatmap, readiness bands,
programme uptake and measured training effectiveness (pre/post score gain), an
under-performing-programme watchlist, an officials register, and an audit trail.

The **skill demand forecast** is deliberately inspectable rather than a black box, because
an administrator has to be able to explain to a Secretary why the office will be short of
cloud and AI skills in two years:

```
demand_t = demand_0 × (1 + g)^t     g from emerging-tech status, how many divisions list it
                                    as a strategic priority, and its domain
supply_t = supply_0 + u × t         u = the office's own OBSERVED uplift rate, derived from
                                    its actual completion record — not an assumed constant
risk     = projected shortfall × criticality × share of workforce exposed
```

Every input to that appears on the dashboard. The **capacity plan** converts the aggregate
gap into officer-hours and officer-days and ranks programmes by *gap closed per learning
hour* — a commissioning list, not just a chart.

---

## Why it runs offline

The semantic engine is **TF-IDF (1–2 grams) → truncated SVD → L2-normalised**, built with
scikit-learn over the competency framework, the course catalogue and role descriptions in one
shared vector space. This is a genuine distributional semantic model: free text like *"automating
IIP validation with python scripts"* matches `TEC-PYTHON` and `STA-DATA-QUALITY` without any
keyword being identical.

That choice is why the platform:

- works on an air-gapped government network,
- has no model download, no GPU, and no per-query API cost,
- and **cannot fail during a live demonstration** because a key expired or Wi-Fi dropped.

If `sentence-transformers` is installed, the index transparently upgrades to transformer
embeddings — the module's public API does not change. That is the *only* difference between
this and a production deployment with a GPU.

The same principle governs the LLM-dependent features. The assessment engine and the
assistant use a hosted LLM **when one is configured** and fall back to a real local NLP
pipeline when one is not. Set:

```bash
export LLM_PROVIDER=openai        # or anthropic | gemini
export LLM_API_KEY=sk-...
export LLM_MODEL=gpt-4o-mini      # optional
export LLM_BASE_URL=...           # optional — an on-prem or departmental gateway
```

LLM-generated questions are **validated before acceptance** (four distinct options, valid
answer index, no "all of the above", grounded explanation); anything that fails is discarded
and topped up from the local engine. A bad model response degrades the output — it never
breaks the feature.

---

## iGOT Karmayogi integration

All iGOT traffic goes through `backend/igot.py`, so switching from the bundled demo
catalogue to the live Karmayogi APIs is configuration, not code:

```bash
export IGOT_MODE=live
export IGOT_BASE_URL=https://igotkarmayogi.gov.in/api
export IGOT_API_KEY=...
export IGOT_ORG_ID=...
```

Endpoints modelled: content search (catalogue), course enrolment, user enrolment/completion
status, and competency score write-back to the officer's Karmayogi profile. Every live
response is **normalised into the internal course record shape** — the rest of the platform
never sees an iGOT payload.

If a live call fails, the adapter **serves the cached catalogue and flags the degradation**
rather than taking the platform down. That is the behaviour a government service is expected
to have when an upstream dependency is unavailable, and the degraded state is visible on the
System & Audit screen.

The catalogue ships with **70 programmes**: 55 modelled on the iGOT Karmayogi repository
across statistical, technical, digital-governance and behavioural domains, plus **15 NSSTA
TPAC-calendar training programmes**, which the problem statement asks for explicitly and
which are usually missed.

---

## Security

| Requirement | Implementation |
|---|---|
| Authentication | Token sessions with server-side revocation and 12-hour expiry |
| Password storage | PBKDF2-HMAC-SHA256, 120,000 iterations, per-user salt — stdlib only |
| Role-based access control | Every `/api/admin/*` route closed to learners; denials audited |
| SQL injection | Parameterised queries throughout; no string-built SQL |
| Upload safety | 8 MB cap, extension allow-list, size checked before parse |
| Data isolation | Officials can only read their own assessments and enrolments (tested) |
| Transport hardening | CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` |
| Auditability | Append-only log of logins, failures, profile changes and RBAC denials |

Single Sign-On is stubbed at the login screen; the token layer is shaped so a Parichay/NIC
SSO assertion drops into `POST /api/auth/login` without touching anything downstream.

---

## Architecture

```
run.py                     entry point — seeds on first run, then serves

backend/
  app.py                   Flask REST API, RBAC, analysis cache, static SPA host
  db.py                    SQLite schema, PBKDF2 password hashing, query helpers
  igot.py                  iGOT Karmayogi adapter — demo/live, normalisation, degradation
  data/
    competencies.py        46-competency framework, 4 domains, 0–5 proficiency scale
    roles.py               14 roles, target profiles, criticality, career ladder,
                           division priorities
    courses.py             70 programmes: iGOT Karmayogi + NSSTA TPAC
    seed.py                deterministic synthetic workforce generator
  ai/
    embeddings.py          shared TF-IDF→SVD semantic index (+ optional transformers)
    profiler.py            six-signal competency inference with evidence trails
    gap.py                 prioritised gap analysis, role + promotion readiness
    recommender.py         hybrid scoring + submodular path construction
    mcq.py                 assessment engine: extraction → NLP → questions → grading
    assistant.py           retrieval-grounded virtual assistant
    analytics.py           workforce analytics + inspectable demand forecast
    llm.py                 optional LLM provider abstraction (stdlib transport)

frontend/                  zero-build SPA — hand-rolled SVG charts, no framework, no CDN
tests/test_platform.py     70 tests
```

**Ports cleanly.** SQLite → PostgreSQL is a connection-factory change. The frontend talks
only to the documented REST API, so a React rewrite touches no backend code. The AI engines
are pure functions over dictionaries, callable without Flask.

---

## Requirements coverage

| Problem-statement requirement | Where |
|---|---|
| AI-based competency assessment | `ai/profiler.py` — six-signal inference, confidence, evidence trails |
| Automated skill-gap analysis | `ai/gap.py` — current role, next role, division priorities |
| Seamless iGOT integration | `igot.py` — catalogue, enrolment, progress sync, competency write-back |
| Personalised recommendations of iGOT modules **and NSSTA TPAC programmes** | `ai/recommender.py`; TPAC programmes are first-class in the catalogue |
| AI-generated MCQs and quizzes from uploaded content | `ai/mcq.py` — docx/pptx/pdf/text → questions → instant grading with explanations |
| Interactive learner dashboard | Dashboard, Skill Gaps, Learning Path, My Learning |
| Interactive administrator dashboard | Workforce Overview, Competency Map, Skill Forecast, Capacity Plan, Officials Register |
| Predictive analytics for future skill needs | `ai/analytics.py` — inspectable demand/supply projection |
| Adaptive assessment & instant feedback | Difficulty mix, Bloom tagging, per-competency feedback, scores fed back into the profile |
| Multilingual learning resources | Language metadata on every course; learner language preference |
| Virtual assistant | `ai/assistant.py` — retrieval-grounded, no hallucinated course names |
| Secure, scalable, interoperable web platform | RBAC, PBKDF2, audit log, CSP, documented REST API, SSO-shaped auth |

---

## API

All endpoints return JSON. Authenticate with `Authorization: Bearer <token>`.

```
POST   /api/auth/login                      GET    /api/health
POST   /api/auth/logout                     GET    /api/framework
GET    /api/me                              GET    /api/catalogue?q=&source=&level=
GET    /api/me/profile                      GET    /api/catalogue/<course_id>
PUT    /api/me/profile                      GET    /api/me/enrolments
GET    /api/me/gaps                         POST   /api/me/enrol
GET    /api/me/recommendations              POST   /api/me/enrolments/<id>/progress
GET    /api/me/path

POST   /api/assessments/generate            POST   /api/assistant
POST   /api/assessments/<id>/submit         GET    /api/assistant/prompts
GET    /api/assessments
GET    /api/assessments/<id>

GET    /api/admin/overview                  GET    /api/admin/capacity-plan
GET    /api/admin/competencies              GET    /api/admin/officials
GET    /api/admin/forecast                  GET    /api/admin/audit
```

---

## Known limits — stated honestly

- The competency framework, role targets and course catalogue are **modelled on** published
  MoSPI/NSSTA/iGOT structures, not extracted from live departmental systems. Swapping in the
  real framework means replacing three data files.
- The demo workforce is synthetic and deterministic. All analytics are computed live from it —
  nothing on any dashboard is hard-coded.
- PDF text extraction needs `pypdf` or `pdfminer.six`; without one, PDFs are rejected with a
  clear message rather than failing silently. DOCX, PPTX and text need nothing.
- The local question generator handles well-structured prose well and slide fragments less
  well. Configure an LLM for materially better questions on messy input.
- The demand forecast is a transparent parametric model, not a trained one. With real
  historical competency data it should be replaced by a fitted model — the interface is
  already shaped for that.
