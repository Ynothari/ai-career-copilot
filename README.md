# AI Career Copilot (Production-Ready Starter)

## Problem
Students often **lack career clarity**: they don’t know which roles fit their background, what skills they’re missing, or what to learn next.

## Solution
An **AI-based personalized career assistant** that analyzes a student’s resume and returns:
- Career role recommendations with clear reasoning
- Skill gap analysis vs. role requirements
- A 30/60/90-day learning roadmap with projects and tools

## Impact
This improves decision-making by helping students:
- Choose realistic target roles faster
- Focus on the highest-ROI skills
- Follow a structured plan instead of random learning

---

## Architecture
- **Backend**: FastAPI (Python)
  - Resume ingestion + parsing (PDF/DOCX)
  - Hybrid intelligence: deterministic skill matching + LLM reasoning
  - Structured output validation (Pydantic schema)
  - Lightweight memory store (`X-User-Id` → saved analyses)
- **Frontend**: Streamlit
  - Tabs: Analyze + History
  - Progress + score visualization
- **AI Providers**: OpenAI or Gemini (configurable via env)
- **Resume parsing**: `pypdf` (PDF), `python-docx` (DOCX)

---

## Key Innovation
- **Hybrid AI + rule-based system** (not just prompts)
  - `ROLE_REQUIREMENTS` + real-world job dataset (`backend/app/data/job_descriptions.sample.json`)
  - Deterministic skill-gap analysis: missing skills + match% + score (0–100)
  - LLM used for explanation, roadmap generation, and suggestions (with schema enforcement)

Example resume impact lines this app generates:
- “Implemented hybrid AI + rule-based system for deterministic skill-gap analysis”
- “Developed scoring system to quantify job-role compatibility (0–100)”
- “Aligned recommendations with real-world job requirements from a curated job dataset”

---

## Folder Structure
```text
backend/
  app/
    api/
    core/
    data/
    services/
    main.py
  requirements.txt
frontend/
  streamlit_app.py
  requirements.txt
prompts/
  career_copilot_system.md
  career_copilot_user.md
utils/
  __init__.py
  prompt_loader.py
  text_cleaning.py
.env.example
```

---

## Quickstart (Windows / PowerShell)

### 1) Create environment variables
Copy `.env.example` to `.env` and fill in **one** provider:
- **OpenAI**: `OPENAI_API_KEY`
- **Gemini**: `GEMINI_API_KEY`

Also set:
- `AI_PROVIDER=openai` or `AI_PROVIDER=gemini`

### 2) Run Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Backend health check:
- `http://localhost:8000/health`

### 3) Run Frontend (Streamlit)
Open a new terminal:
```powershell
cd frontend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:BACKEND_URL="http://localhost:8000"
streamlit run streamlit_app.py
```

---

## API
### `POST /v1/resume/analyze`
Multipart form-data:
- `file`: PDF or DOCX
- `target_role` (optional): e.g. “Data Analyst”

Returns structured JSON:
- `profile`: extracted skills + experience level (+ target role)
- `roles`: recommended roles + reasons
- `gaps`: deterministic missing/matched skills vs role requirements
- `resume_impact_lines`: paste-ready resume bullets
- `roadmap`: 30/60/90-day plan
- `suggestions`: projects, tools, next steps

### `GET /v1/resume/history`
Uses header `X-User-Id` (sent by Streamlit) to return prior analyses.

---

## Deployment (Recommended)
### Backend → Render or Railway
- **Containerize** (recommended) or deploy from repo
- Set environment variables:
  - `AI_PROVIDER` and the matching API key (`OPENAI_API_KEY` or `GEMINI_API_KEY`)
  - `OPENAI_MODEL` / `GEMINI_MODEL` (optional)
- Expose port `8000` and run:
  - `uvicorn app.main:app --host 0.0.0.0 --port 8000`

### Frontend → Streamlit Community Cloud
- Set Streamlit app path to: `frontend/streamlit_app.py`
- Add an environment variable:
  - `BACKEND_URL` = your deployed backend base URL

---

## Notes for Production
- Add auth (JWT/OAuth), rate limiting, and a persistent store (Postgres/Redis) for user sessions and caching.
- Put the backend behind a reverse proxy (Nginx) and use managed secrets (Vault/KeyVault/Secrets Manager).

---

## Key Innovations
- **Hybrid AI + deterministic scoring**
  - Rule-based engine + LLM reasoning (not just prompts)
  - Weighted scoring model (core / secondary / nice-to-have)
- **Explainable scoring system**
  - Human-readable `score_explanation` per role
  - Evaluation metadata (`scoring_version`, `deterministic`) for stability
- **Real job data grounding**
  - `ROLE_REQUIREMENTS` + scaled AI/ML dataset (`backend/app/data/job_descriptions.json`)
  - Skills / tools derived from multiple realistic job descriptions

---

## Architecture
- **Backend**: FastAPI (Python)
  - Resume ingestion + parsing (PDF/DOCX)
  - Hybrid intelligence: deterministic skill matching + LLM reasoning
  - Structured output validation (Pydantic schema)
  - Lightweight memory store (`X-User-Id` → saved analyses)
- **Frontend**: Streamlit
  - Tabs: Analyze + History
  - Score visualization + best-fit role badge
- **Data**:
  - Realistic AI/ML job dataset in `backend/app/data/job_descriptions.json`
  - Derived role requirements + skills

### Architecture Diagram

```text
User
  ↓
Streamlit UI (Upload Resume, Select Target Role)
  ↓
FastAPI Backend
  ↓
Resume Parser (PDF/DOCX → text)
  ↓
Hybrid Engine
  ├─ Deterministic Matching + Weighted Scoring
  │    (role requirements + job dataset)
  └─ LLM (OpenAI/Gemini)
        (explanations, roadmap, suggestions)
  ↓
Structured JSON (profile, roles, gaps, roadmap, suggestions)
  ↓
UI Rendering + PDF Export + History
```

---

## Impact
- **Reduces career decision confusion** by surfacing clear, explainable role matches.
- **Improves job-role alignment accuracy** using deterministic, weighted scoring.
- **Produces actionable plans** via structured 30/60/90 day roadmaps and resume impact lines.

---

## Real-world Applications
- **Students**: understand realistic target roles and concrete next steps.
- **EdTech platforms**: embed AI-powered career guidance into learning products.
- **Career counseling systems**: augment human counselors with data-backed recommendations.

