https://career-x-kso7n27y6-kowsi4.vercel.app/?utm_source=chatgpt.com# CareerX AI — Intelligent Personalized Career Development & Placement Readiness Platform

CareerX AI is a full-stack SaaS placement readiness platform built with **React + TypeScript + Tailwind CSS**, **Python FastAPI**, and **PostgreSQL** (with automatic SQLite local development fallback).

---

## Architecture Overview

```
frontend/ (React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide)
   └── /api/v1 (JWT Bearer Auth)
backend/ (FastAPI, SQLAlchemy 2.0, Pydantic v2, ReportLab, pypdf, python-docx)
   ├── Sandboxed Code Executor (Judge0 / Wandbox / Isolated Python & Java Subprocess)
   ├── Configurable LLM Client (Gemini, OpenAI, Groq, OpenRouter, Ollama)
   ├── GitHub Repository Verifier (REST API)
   └── PostgreSQL 16 (Prod) / SQLite (Local Dev)
```

### Implemented Modules
1. **Authentication & Onboarding (`/login`, `/register`):** JWT Bearer auth + bcrypt password hashing, student & admin RBAC, automatic onboarding metrics provisioning.
2. **Student Dashboard (`/dashboard`):** Placement Readiness Ring, multi-week trajectory chart, coding & aptitude performance, DB-persisted daily tasks, learning progress, weak topics, and prioritized next activities.
3. **Coding Practice (`/coding`):** Python, Java, C, and C++ online editor, Beginner/Intermediate/Advanced topic-wise problems, real test-case evaluation, submission history, progressive hints, complexity explanations, accuracy & solve-time tracking.
4. **Quiz System (`/quizzes`):** Timed Programming, Aptitude, and Technical MCQ assessments with countdown auto-submit, server-side scoring, answer explanations, and attempt history.
5. **Gamified Learning (`/challenges`):** Daily coding challenges, debugging games, find-the-output challenges, identify-the-error games, XP points, achievement badges, learning streaks, and live leaderboard.
6. **AI Career Mentor (`/mentor`):** Multi-session LLM chatbot grounded in the student's actual profile, coding history, quiz performance, weak topics, and interview scores.
7. **AI Skill Gap Analysis (`/skills`):** Topic-wise accuracy breakdown, repeated mistake tracker, remedial exercise matching, daily plan sync, and LLM-generated 3-phase learning roadmaps.
8. **AI Mock Interviews (`/interviews`):** Dynamic Technical, HR, Java, Python, and Aptitude interviews with per-turn technical & communication scoring, feedback, and final performance reports.
9. **AI Project Recommendations (`/projects`):** Tailored project blueprints with problem statements, stacks, features, development roadmaps, and live GitHub API verified repository links.
10. **AI Resume Builder (`/resume`):** Structured editor for contact details, education, skills, projects, internships, certifications, achievements, 3 templates, LLM summary generation, and ReportLab PDF export.
11. **ATS Resume Analyzer (`/ats`):** Real `.pdf` and `.docx` upload & text extraction, job description keyword matching, skill gap identification, section-wise feedback, and a **transparent estimated compatibility score**.
12. **Performance Analytics (`/analytics`):** 8-pillar database-backed analytics across coding, quizzes, weak topics, learning tracks, interview scores, daily activity, skill improvement deltas, and placement readiness.
13. **Admin Dashboard (`/admin`):** Role-restricted admin control center for student management, coding question CRUD, quiz CRUD, gamified learning content CRUD, and platform analytics.

---

## Local Development Setup

### Prerequisites
- Node.js 20+ & npm
- Python 3.11+
- (Optional) PostgreSQL 16 or Docker Desktop

### 1. Configure Backend Environment
```bash
cd backend
cp .env.example .env
```
Edit `backend/.env`:
- **Database:** Leave `DATABASE_URL=sqlite:///./careerx.db` for zero-config local dev, or set `DATABASE_URL=postgresql+psycopg://<db_user>:<strong_db_password>@localhost:5432/careerx_ai`.
- **Google Gemini API Key (required for AI Mentor, AI Roadmaps, AI Mock Interviews, AI Project Recommendations, AI Resume Summary):**
  1. Generate a key from Google AI Studio (`https://aistudio.google.com/apikey`).
  2. Set `LLM_PROVIDER=gemini`, `GEMINI_API_KEY=<your-gemini-api-key>`, and `LLM_MODEL=gemini-3.5-flash-lite` in `backend/.env` (never commit `backend/.env` or expose keys in `frontend/`).
  3. Alternative providers: you may also set `LLM_API_KEY` with `LLM_PROVIDER=openai|groq|openrouter`, or `LLM_PROVIDER=ollama` with `LLM_BASE_URL=http://127.0.0.1:11434/v1`.
- **Judge0 (optional):** Set `JUDGE0_API_URL` (and `JUDGE0_API_KEY` if using RapidAPI) to route code execution through Judge0; otherwise Python/Java use isolated local sandboxes and C/C++ use Wandbox.

### 2. Run Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

### 3. Run Frontend
```bash
cd frontend
npm install
npm run dev
```
App URL: `http://127.0.0.1:5173/`

### Account Setup & Security
- **Student Accounts:** Register directly via `/register` (each new student starts cleanly with zero progress; email/password reset is supported via `/forgot-password`).
- **Local Development (`ENVIRONMENT=development`):** When `ENABLE_DEMO_SEED=true`, local development automatically provisions demo/admin convenience accounts locally — no default passwords are published here.
- **Production (`ENVIRONMENT=production`):** Automatic creation of default demo student and default admin accounts is **strictly disabled**. Before starting in production:
  1. Set a unique random 32+ character `JWT_SECRET_KEY` (e.g. `python -c "import secrets; print(secrets.token_urlsafe(48))"`).
  2. Configure PostgreSQL credentials (`DATABASE_URL` / `POSTGRES_PASSWORD`), `CORS_ORIGINS`, SMTP settings, and `GEMINI_API_KEY` only inside `backend/.env` (never committed).
  3. Set secure `ADMIN_EMAIL` and `ADMIN_PASSWORD` (12+ chars) in `backend/.env` or run `python -m app.scripts.create_admin` from `backend/`.

---

## Production Deployment (Docker Compose)

1. Create `backend/.env` from `backend/.env.example` with `ENVIRONMENT=production`, a strong `JWT_SECRET_KEY`, `CORS_ORIGINS`, `POSTGRES_PASSWORD`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, SMTP credentials, and `GEMINI_API_KEY`.
2. Export `POSTGRES_PASSWORD` and `CORS_ORIGINS` (or place them in a root `.env`, ignored by `.gitignore`) and build:
   ```bash
   docker compose up -d --build
   ```
3. Place TLS/HTTPS termination (reverse proxy such as Caddy, Cloudflare, or Nginx with SSL certificates) in front of the app before exposing it publicly.

---

## API Endpoint Reference (`/api/v1`)
- `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- `GET /dashboard`, `GET/POST /tasks`, `PATCH/DELETE /tasks/{id}`, `GET/PATCH /profile`
- `GET /coding/problems`, `GET /coding/problems/{slug}`, `POST /coding/problems/{slug}/run`, `POST /coding/problems/{slug}/submit`, `GET /coding/submissions`
- `GET /quizzes`, `GET /quizzes/{slug}`, `POST /quizzes/{slug}/submit`, `GET /quizzes/history/all`, `GET /quizzes/attempts/{id}`
- `GET /gamification/overview`, `POST /gamification/challenges/{slug}/submit`, `GET /gamification/leaderboard`
- `GET /personalized/insights`, `POST /personalized/generate-plan`, `GET /personalized/full-analytics`
- `GET /mentor/status`, `GET/POST /mentor/sessions`, `GET/DELETE /mentor/sessions/{id}`, `POST /mentor/sessions/{id}/messages`
- `GET /skills/ai-roadmap/latest`, `POST /skills/ai-roadmap/generate`
- `GET/POST /interviews`, `GET /interviews/{id}`, `POST /interviews/{id}/answer`
- `GET /projects`, `POST /projects/recommend`
- `GET/PUT /resume`, `POST /resume/generate-summary`, `GET /resume/export-pdf`
- `POST /ats/analyze`, `GET /ats/history`
- `GET /admin/analytics`, `GET /admin/students`, `PATCH /admin/students/{id}`, `GET/POST/DELETE /admin/questions`, `GET/POST/DELETE /admin/quizzes`, `GET/POST/DELETE /admin/content`

---

## Automated Tests
Run from `backend/`:
```bash
$env:PYTHONPATH="."; .\.venv\Scripts\python.exe tests\test_stage2_e2e.py
$env:PYTHONPATH="."; .\.venv\Scripts\python.exe tests\test_stage3_ai.py
$env:PYTHONPATH="."; .\.venv\Scripts\python.exe tests\test_stage4_e2e.py
```
