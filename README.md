# AgentCampus

<div align="center">

**Multi-Tenant Academic Operations, Vector RAG Study Workspace & Human-in-the-Loop AI Platform**

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7+-blue.svg)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.117+-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-blue.svg)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-blue.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[Overview](#-overview) • [Architecture](#-system-architecture) • [Prerequisites](#-prerequisites) • [Quick Start](#-quick-start) • [Environment & Auth](#-environment-variables--supabase-auth) • [Database & API](#-database-models--api-endpoints) • [Troubleshooting](#-troubleshooting)

</div>

---

## 🎓 Overview

**AgentCampus** combines institutional academic operations with an AI-powered study workspace and **Human-in-the-Loop approval queues**:

- **Multi-Tenant Academic Management**: Institution-scoped (`institution_id`) departments, courses, enrollments, timetables, attendance, assignments, submissions, and campus notices with RBAC roles (`admin`, `coordinator`, `faculty`, `student`).
- **Human-in-the-Loop AI Approval Queue**: AI-generated actions (grade recommendations, attendance flags, notice drafts) are stored in `ai_workflow_tasks` (`pending_approval`) until reviewed and approved/rejected by an authorized user.
- **Personal AI Study Workspace**: Project-based document ingestion, vector RAG chat (`pgvector` + Azure OpenAI embeddings), quizzes, flashcards, mind maps, notes, and study plans.
- **Async Background Worker**: Queue-driven worker (`edu-worker`) backed by Azure Storage Queues / Azurite for document processing, AI generation, and bulk data jobs.

Repository: **https://github.com/gaurav-khairnar/Agent-Campus.git**

---

## 🏗️ System Architecture

```text
AgentCampus/
├── src/
│   ├── edu-api/            # FastAPI REST API (port 8000)
│   ├── edu-worker/         # Background queue worker (AI & ingestion jobs)
│   ├── edu-web/            # React 19 + Vite + TanStack Router SPA (port 3000)
│   └── shared/
│       ├── ai/             # RAG & AI agent workflows
│       ├── core/           # Domain services (AcademicService, AIWorkflowService, etc.)
│       ├── db/             # SQLAlchemy models & Alembic migrations
│       └── queue/          # Azure Storage Queue client & task models
├── deploy/                 # Azure deployment / Terraform definitions
├── docs/                   # Additional documentation (see docs/LOCAL_DEVELOPMENT.md)
├── alembic.ini             # Alembic migration configuration
├── docker-compose.yaml     # Full local stack (web, api, worker, db, azurite)
└── pyproject.toml          # uv Python workspace definition
```

### How Services Connect Locally

| Component | Runs via | Port | Notes |
| :--- | :--- | :--- | :--- |
| **Web Frontend** (`edu-web`) | Docker (`web`) or `pnpm dev` | `3000` | Built with Vite + served by Nginx on port `3000` (mapped to container port `80`); reads `VITE_*` build args from root `.env`. |
| **REST API** (`edu-api`) | Docker (`api`) | `8000` | OpenAPI docs at `/` and health check at `/health`. |
| **Worker** (`edu-worker`) | Docker (`worker`) | — | Polls Azurite storage queue (`ai-generation-tasks`) and processes jobs. |
| **Database** (`db`) | Docker (`pgvector/pgvector:pg16`) | `5432` | Local PostgreSQL 16 + `pgvector` database for all app tables and embeddings. |
| **Storage Emulator** (`azurite`) | Docker (`azurite`) | `10000–10002` | Local Blob (`10000`), Queue (`10001`), and Table (`10002`) emulator. |
| **Authentication** (Supabase) | **Hosted Supabase (external)** | HTTPS | **Not** included in Docker; used for user auth and JWT verification. |

---

## 📋 Prerequisites

- **Docker & Docker Compose**
- **Node.js 18+** & **pnpm**
- **Python 3.12+** & **uv**
- **Supabase Project** (for user sign-in/sign-up and JWT verification)
- **Azure OpenAI / Azure Document Intelligence** credentials (required for document processing and RAG/AI generation features)

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/gaurav-khairnar/Agent-Campus.git
cd Agent-Campus
```

### 2. Configure Root `.env`
Copy `.env.example` to `.env` in the **repository root** (`./.env`) and fill in your Supabase and Gemini (or Azure OpenAI) credentials. Both `docker-compose.yaml` and the Vite frontend (`src/edu-web/vite.config.ts`) load environment variables from this root `.env` file.

```bash
cp .env.example .env
```

```env
# Frontend (Vite)
VITE_SERVER_URL=http://localhost:8000
VITE_SUPABASE_URL=https://<your-project-ref>.supabase.co
VITE_SUPABASE_ANON_KEY=<your-supabase-anon-key>

# Backend Database (inside Docker network uses host "db")
DATABASE_URL=postgresql+psycopg2://postgres:postgres@db:5432/postgres

# Supabase Auth (Backend JWT verification)
SUPABASE_URL=https://<your-project-ref>.supabase.co
SUPABASE_JWT_SECRET=<your-supabase-jwt-secret>

# Local Azurite Storage (inside Docker network uses host "azurite")
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey=Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/K1SZFPTOtr/KBHBeksoGMGw==;BlobEndpoint=http://azurite:10000/devstoreaccount1;QueueEndpoint=http://azurite:10001/devstoreaccount1;

# Gemini AI (recommended for local dev; uses OpenAI-compatible endpoint)
GEMINI_API_KEY=<your-gemini-api-key>
GEMINI_MODEL=gemini-4-hydrogen
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
```

### 3. Start the Full Stack (Docker)
Start the frontend (`web`), REST API (`api`), background worker (`worker`), PostgreSQL (`db`), and Azurite (`azurite`) together in one command:
```bash
docker compose up --build
```
Wait until `db` is ready, `api` logs `Uvicorn running on http://0.0.0.0:8000`, and `web` is up.

### 4. Run Database Migrations
In a separate terminal from the repository root, run Alembic against the exposed host port `localhost:5432`:

**PowerShell (Windows):**
```powershell
$env:DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/postgres"
uv run alembic upgrade head
```

**Bash (macOS/Linux):**
```bash
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/postgres"
uv run alembic upgrade head
```

### 5. Open the Applications
- **Web Frontend**: `http://localhost:3000`
- **FastAPI OpenAPI Reference (Scalar)**: `http://localhost:8000`
- **API Health Check**: `http://localhost:8000/health`

*(Optional for frontend hot-reload dev)*: If you prefer running Vite outside Docker with HMR instead of the `web` container:
```bash
docker compose up --build api worker db azurite
cd src/edu-web && pnpm install && pnpm dev
```

---

## 🔐 Environment Variables & Supabase Auth

- **No local Supabase container**: PostgreSQL runs locally in Docker (`db`), while authentication relies on an external **Supabase project**.
- **How auth works**:
  1. The frontend signs users in via `@supabase/supabase-js` using `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`.
  2. API requests include `Authorization: Bearer <supabase_access_token>`.
  3. The backend (`src/edu-api/auth.py`) validates the JWT using `SUPABASE_JWT_SECRET` (HS*) or `{SUPABASE_URL}/auth/v1/.well-known/jwks.json` (ES256/RS256), then auto-provisions/loads the user in the local `users` table (`get_or_create_user_from_token`).
- **Note on One-Click Demo Accounts**: `/sign-in` includes local development role buttons (`admin`, `coordinator`, `faculty`, `student`) that store `agentcampus_demo_user` in `sessionStorage` without creating a Supabase JWT. Protected dashboard routes and backend endpoints (`Depends(get_current_user)`) still require a valid Supabase session unless you wire up your own Supabase users or local auth bypass.

---

## 🗄️ Database Models & API Endpoints

### Core Academic & AI Models (`src/shared/db/src/edu_db/models.py`)

| Model | Table | Key Columns |
| :--- | :--- | :--- |
| `Institution` | `institutions` | `id`, `name`, `code`, `domain`, `settings` |
| `Department` | `departments` | `id`, `institution_id`, `name`, `code` |
| `Course` | `courses` | `id`, `institution_id`, `department_id`, `code`, `name`, `credits`, `faculty_id` |
| `Enrollment` | `enrollments` | `id`, `institution_id`, `course_id`, `student_id`, `status`, `enrolled_at` |
| `Timetable` | `timetables` | `id`, `institution_id`, `course_id`, `day_of_week`, `start_time`, `end_time`, `room` |
| `Attendance` | `attendance` | `id`, `institution_id`, `course_id`, `student_id`, `date`, `status`, `marked_by` |
| `Assignment` | `assignments` | `id`, `institution_id`, `course_id`, `title`, `description`, `due_date`, `created_by` |
| `Submission` | `submissions` | `id`, `assignment_id`, `student_id`, `file_url`, `grade`, `feedback`, `ai_grade_draft`, `approved_by` |
| `Notice` | `notices` | `id`, `institution_id`, `title`, `content`, `target_role`, `is_published`, `approved_by` |
| `AIWorkflowTask` | `ai_workflow_tasks` | `id`, `institution_id`, `workflow_type`, `payload`, `status`, `created_by`, `approved_by`, `comment` |

### Key API Endpoints (`src/edu-api/routers/`)

- **Health & Auth**:
  - `GET /health` — API health check
  - `GET /api/v1/auth/me` — Current authenticated user profile
- **Academic Operations (`/api/v1/academic`)** *(requires `Authorization` + `X-Institution-Id` header on tenant-scoped routes)*:
  - `GET / POST /api/v1/academic/institutions`
  - `GET / POST /api/v1/academic/departments`
  - `GET / POST /api/v1/academic/courses`
  - `POST /api/v1/academic/enrollments`
  - `GET / POST /api/v1/academic/attendance`
  - `GET / POST /api/v1/academic/assignments`
  - `GET / POST /api/v1/academic/notices`
- **Bulk Import (`/api/v1/academic/import`)**:
  - `POST /api/v1/academic/import/json` — Upload JSON file (`multipart/form-data`) to create departments and courses
- **AI Approval Queue (`/api/v1/ai-approval`)**:
  - `GET /api/v1/ai-approval/queue` — List pending AI workflow tasks
  - `POST /api/v1/ai-approval/tasks` — Create a pending approval task
  - `POST /api/v1/ai-approval/tasks/{task_id}/approve` — Approve a task
  - `POST /api/v1/ai-approval/tasks/{task_id}/reject` — Reject a task
- **Learning Workspace**: `/api/v1/projects`, `/api/v1/documents`, `/api/v1/chats`, `/api/v1/notes`, `/api/v1/quizzes`, `/api/v1/flashcard-groups`, `/api/v1/practice-records`, `/api/v1/mind-maps`, `/api/v1/study-plans`, `/api/v1/usage`, `/api/v1/users`

---

## 🛠️ Troubleshooting

- **Frontend not reachable on `http://localhost:3000`**: Run `docker compose up --build` (which starts `web` mapped to `3000:80`) or start Vite manually with `cd src/edu-web && pnpm dev`. If you change `VITE_*` variables in `.env`, rebuild the `web` image with `docker compose up --build web`.
- **Frontend returns `401 Unauthorized` from API**: Ensure `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `SUPABASE_URL`, and `SUPABASE_JWT_SECRET` in root `.env` belong to the same active Supabase project, and sign in with a Supabase user account.
- **Database table missing errors**: Run `uv run alembic upgrade head` with `DATABASE_URL` pointing to `localhost:5432` after `db` is up.
- **Azurite CLI flag error (`unknown option blob-host`)**: `docker-compose.yaml` uses Azurite's camelCase flags (`--blobHost`, `--queueHost`, `--tableHost`). Rebuild/restart with `docker compose up --build`.
- **More details**: See [docs/LOCAL_DEVELOPMENT.md](docs/LOCAL_DEVELOPMENT.md).

---

## 📄 License

This project is licensed under the **MIT License**.
