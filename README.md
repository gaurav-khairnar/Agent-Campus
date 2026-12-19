# AgentCampus

<div align="center">

**Multi-Tenant Academic Operations, Vector RAG Study Workspace & Human-in-the-Loop AI Platform**

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7+-blue.svg)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.117+-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-blue.svg)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-blue.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[Overview](#-overview) • [Architecture](#-system-architecture) • [Prerequisites](#-prerequisites) • [Quick Start](#-quick-start) • [Authentication](#-postgresql-authentication) • [Database & API](#-database-models--api-endpoints) • [Troubleshooting](#-troubleshooting)

</div>

---

## 🎓 Overview

**AgentCampus** combines institutional academic operations with an AI-powered study workspace and **Human-in-the-Loop approval queues**, running **100% locally in Docker with PostgreSQL**:

- **Multi-Tenant Academic Management**: Institution-scoped (`institution_id`) departments, courses, enrollments, timetables, attendance, assignments, submissions, and campus notices with RBAC roles (`admin`, `coordinator`, `faculty`, `student`).
- **PostgreSQL Authentication & JWT**: Email/password registration, sign-in, PBKDF2-SHA256 password hashing, and signed HS256 JWT sessions backed directly by the `users` table in PostgreSQL (no external auth service required).
- **Human-in-the-Loop AI Approval Queue**: AI-generated actions (grade recommendations, attendance flags, notice drafts) are stored in `ai_workflow_tasks` (`pending_approval`) until reviewed and approved/rejected by an authorized user.
- **Personal AI Study Workspace**: Project-based document ingestion, vector RAG chat (`pgvector` + Gemini or Azure OpenAI embeddings), quizzes, flashcards, mind maps, notes, and study plans.
- **Async Background Worker**: Queue-driven worker (`edu-worker`) backed by Azurite / Azure Storage Queues for AI generation and background tasks.

Repository: **https://github.com/gaurav-khairnar/Agent-Campus.git**

---

## 🏗️ System Architecture

```text
AgentCampus/
├── src/
│   ├── edu-api/            # FastAPI REST API + PostgreSQL JWT Auth (port 8000)
│   ├── edu-worker/         # Background queue worker (AI & ingestion jobs)
│   ├── edu-web/            # React 19 + Vite + TanStack Router SPA + Nginx proxy (port 3000)
│   └── shared/
│       ├── ai/             # RAG & AI agent workflows
│       ├── core/           # Domain services (AcademicService, UserService, ChatService, etc.)
│       ├── db/             # SQLAlchemy models & Alembic migrations
│       └── queue/          # Azure Storage Queue client & task models
├── deploy/                 # Azure deployment / Terraform definitions
├── docs/                   # Additional documentation (see docs/LOCAL_DEVELOPMENT.md)
├── alembic.ini             # Alembic migration configuration
├── docker-compose.yaml     # Full local stack (web, api, worker, db, azurite)
└── pyproject.toml          # uv Python workspace definition
```

### How Services Connect Locally

| Component | Runs via | Default Port | Notes |
| :--- | :--- | :--- | :--- |
| **Web Frontend** (`edu-web`) | Docker (`web`) or `pnpm dev` | `3000` | Served by Nginx (`WEB_PORT` configurable); proxies `/api/*` directly to `api:8000`. |
| **REST API** (`edu-api`) | Docker (`api`) | `8000` | FastAPI + PostgreSQL JWT auth (`API_PORT` configurable). |
| **Worker** (`edu-worker`) | Docker (`worker`) | — | Polls Azurite storage queue (`ai-generation-tasks`) and processes jobs. |
| **Database** (`db`) | Docker (`pgvector/pgvector:pg16`) | `5432` | Local PostgreSQL 16 + `pgvector` (`DB_PORT` configurable). |
| **Storage Emulator** (`azurite`) | Docker (`azurite`) | `10000–10002` | Local Blob (`10000`), Queue (`10001`), and Table (`10002`) emulator. |

---

## 📋 Prerequisites

- **Docker & Docker Compose**
- **Gemini API Key** (recommended for local AI) or **Azure OpenAI** credentials
- *(Optional for local dev outside Docker)* **Node.js 18+** + **pnpm** and **Python 3.12+** + **uv**

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/gaurav-khairnar/Agent-Campus.git
cd Agent-Campus
```

### 2. Configure Root `.env`
Copy `.env.example` to `.env` in the **repository root** (`./.env`) and set your `JWT_SECRET` and `GEMINI_API_KEY`:

```bash
cp .env.example .env
```

```env
# Frontend (for standalone pnpm dev; Docker Nginx proxies /api automatically)
VITE_SERVER_URL=http://localhost:8000

# Backend Database (inside Docker network uses host "db")
DATABASE_URL=postgresql+psycopg2://postgres:postgres@db:5432/postgres

# PostgreSQL Local JWT Auth
JWT_SECRET=change-me-to-a-random-secret

# Local Azurite Storage (default emulator credentials)
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey=Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/K1SZFPTOtr/KBHBeksoGMGw==;BlobEndpoint=http://azurite:10000/devstoreaccount1;QueueEndpoint=http://azurite:10001/devstoreaccount1;

# Gemini AI (OpenAI-compatible endpoint)
GEMINI_API_KEY=<your-gemini-api-key>
GEMINI_MODEL=gemini-4-hydrogen
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
```

### 3. Start the Full Stack (Docker)
Start `web`, `api`, `worker`, `db`, and `azurite` together:
```bash
docker-compose up -d --build
```
*(If ports `3000`, `8000`, or `5432` are already in use on your machine, override them via `WEB_PORT=3001 API_PORT=8001 DB_PORT=5433 docker-compose up -d --build`.)*

### 4. Apply Database Migrations
Run Alembic inside the running `api` container (works on any OS without needing local Python):
```bash
docker-compose exec api uv run --no-sync alembic -c /app/alembic.ini upgrade head
```
Then restart `api` once if it started before migrations ran so demo accounts seed automatically:
```bash
docker-compose restart api
```

### 5. Open the Applications
- **Web Frontend**: `http://localhost:3000` (or `http://localhost:<WEB_PORT>`)
- **FastAPI OpenAPI Reference (Scalar)**: `http://localhost:8000` (or `http://localhost:<API_PORT>`)
- **API Health Check**: `http://localhost:8000/health`

---

## 🔐 PostgreSQL Authentication

- All user accounts, password hashes (`pbkdf2_sha256`), roles (`admin`, `coordinator`, `faculty`, `student`), and tenant bindings (`institution_id`) are stored directly in PostgreSQL (`users` table).
- `POST /api/v1/auth/register` and `POST /api/v1/auth/login` verify credentials against PostgreSQL and issue signed HS256 JWTs (`JWT_SECRET`).
- On startup (and login), `edu-api` automatically seeds the default institution (`AgentCampus MIT`) and 4 one-click role accounts in PostgreSQL:
  - `admin@agentcampus.edu` / `admin123` (`admin`)
  - `coordinator@agentcampus.edu` / `coord123` (`coordinator`)
  - `faculty@agentcampus.edu` / `faculty123` (`faculty`)
  - `student@agentcampus.edu` / `student123` (`student`)

---

## 🗄️ Database Models & API Endpoints

### Core Academic & AI Models (`src/shared/db/src/edu_db/models.py`)

| Model | Table | Key Columns |
| :--- | :--- | :--- |
| `User` | `users` | `id`, `institution_id`, `name`, `email`, `password_hash`, `role` |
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
  - `POST /api/v1/auth/register` — Register user in PostgreSQL & return JWT
  - `POST /api/v1/auth/login` — Authenticate against PostgreSQL & return JWT
  - `GET /api/v1/auth/me` — Current authenticated user profile
- **Academic Operations (`/api/v1/academic`)**: `/institutions`, `/departments`, `/courses`, `/enrollments`, `/attendance`, `/assignments`, `/notices`
- **Bulk Import**: `POST /api/v1/academic/import/json`
- **AI Approval Queue (`/api/v1/ai-approval`)**: `GET /queue`, `POST /tasks`, `POST /tasks/{task_id}/approve`, `POST /tasks/{task_id}/reject`
- **Learning Workspace**: `/api/v1/projects`, `/api/v1/documents`, `/api/v1/chats`, `/api/v1/notes`, `/api/v1/quizzes`, `/api/v1/flashcard-groups`, `/api/v1/practice-records`, `/api/v1/mind-maps`, `/api/v1/study-plans`, `/api/v1/usage`, `/api/v1/users`

---

## 🛠️ Troubleshooting

- **Port already allocated (`3000`, `8000`, or `5432`)**: Stop the conflicting service/container or pass custom ports:
  ```bash
  WEB_PORT=3001 API_PORT=8001 DB_PORT=5433 docker-compose up -d --build
  ```
- **Database table missing errors**: Run `docker-compose exec api uv run --no-sync alembic -c /app/alembic.ini upgrade head`.
- **Azurite CLI flag error (`unknown option blob-host`)**: `docker-compose.yaml` uses Azurite's camelCase flags (`--blobHost`, `--queueHost`, `--tableHost`).
- **More details**: See [docs/LOCAL_DEVELOPMENT.md](docs/LOCAL_DEVELOPMENT.md).

---

## 📄 License

This project is licensed under the **MIT License**.
