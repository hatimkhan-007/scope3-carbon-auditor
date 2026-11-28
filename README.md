# OmniScope AI

OmniScope AI is an enterprise platform for measuring, managing and auditing Scope 3 (value chain) greenhouse gas emissions. It is being built to follow the GHG Protocol Corporate Value Chain (Scope 3) Standard and to support CSRD and California SB 253 reporting workflows.

> **Project status:** Foundation stage. Only the backend skeleton exists today (FastAPI application, PostgreSQL connection, tenant model and schema). The calculation engine, ingestion, workflows, reporting and the React frontend are planned and are not yet implemented. See [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) for the accurate, current state.

## Target Architecture

```text
omniscope-ai/
├── backend/       # FastAPI REST API, calculation engine, PostgreSQL access
├── frontend/      # React + TypeScript + Vite single-page application (planned)
├── docs/          # Project documentation
└── data/          # Reference data (planned)
```

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic, Pandas |
| Database | PostgreSQL 15+ |
| Infrastructure | Docker, Docker Compose |

## Current Quick Start (Backend Only)

Prerequisites: Python 3.11+ and PostgreSQL 15+.

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows PowerShell: venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp ../.env.example .env         # Windows PowerShell: Copy-Item ..\.env.example .env
uvicorn app.main:app --reload
```

Open the interactive API documentation at `http://127.0.0.1:8000/docs`.

Health endpoints:

- `GET /health` confirms the API process is running.
- `GET /db-health` confirms the PostgreSQL connection and returns HTTP 503 if the database is unreachable.

## Security and Licensing

Role-based access control and tenant isolation are part of the planned design and are not yet implemented. Do not commit real credentials. Use `.env.example` as a template only.

This repository operates under a multi-tiered commercial licensing structure. Contact `licensing@omniscope.ai` for details. See the `LICENSE` file for the full terms.
