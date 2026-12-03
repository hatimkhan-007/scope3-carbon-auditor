# OmniScope AI

OmniScope AI is an enterprise platform for measuring, managing and auditing Scope 3 (value chain) greenhouse gas emissions. It is being built to follow the GHG Protocol Corporate Value Chain (Scope 3) Standard and to support CSRD and California SB 253 reporting workflows.

> **Project status:** Foundation complete (Phase 2 of 9). The database schema, migrations, FastAPI skeleton and React application shell exist. Authentication, the calculation engine, ingestion, workflows and reporting are not implemented yet, and 12 of the 13 frontend pages are placeholders. See [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) for the accurate, current state.

## Target Architecture

```text
omniscope-ai/
├── backend/       # FastAPI REST API, calculation engine, PostgreSQL access
├── frontend/      # React + TypeScript + Vite single-page application
├── docs/          # Project documentation
└── docker-compose.yml
```

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic, Pandas |
| Database | PostgreSQL 15+ |
| Infrastructure | Docker, Docker Compose |

## Quick Start

Prerequisites: Python 3.11+, Node.js 20+, PostgreSQL 15+ (or Docker).

With Docker Compose:

```bash
cp .env.example .env
docker compose up --build
```

Frontend at `http://localhost:5173`, API documentation at `http://localhost:8000/docs`.

Without Docker, see [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md) for exact Linux, macOS and Windows PowerShell commands, database setup, migrations and tests.

## Documentation

- [Implementation status](docs/IMPLEMENTATION_STATUS.md)
- [Development setup](docs/DEVELOPMENT_SETUP.md)
- [Database schema](docs/DATABASE_SCHEMA.md)

The remaining documentation set is written in Phase 9.

## Security and Licensing

Role-based access control and tenant isolation are part of the planned design and are not yet implemented. Do not commit real credentials. Use `.env.example` as a template only.

This repository operates under a multi-tiered commercial licensing structure. Contact `licensing@omniscope.ai` for details. See the `LICENSE` file for the full terms.
