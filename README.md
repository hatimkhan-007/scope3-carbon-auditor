# OmniScope AI

OmniScope AI is an enterprise platform for measuring, managing and auditing Scope 3 (value chain) greenhouse gas emissions. It is being built to follow the GHG Protocol Corporate Value Chain (Scope 3) Standard and to support CSRD and California SB 253 reporting workflows.

> **Project status:** Phase 3 of 9 complete. Implemented: database schema and migrations, sign-in with JWT and refresh-token rotation, role-based permissions, tenant isolation (application layer plus PostgreSQL row-level security), hash-chained audit events, reporting entities, the reporting period lifecycle, and the Reporting Periods and Settings pages. Not implemented yet: suppliers, data ingestion, emission factors, the calculation engine, exceptions, approvals workflow pages, reports and the dashboard. 10 of the 13 frontend pages are still placeholders. See [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) for the accurate, current state.

## Target Architecture

```text
omniscope-ai/
├── backend/       # FastAPI REST API, calculation engine, PostgreSQL access
├── frontend/      # React (JavaScript, JSX) + Vite single-page application
├── docs/          # Project documentation
└── docker-compose.yml
```

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React (JavaScript, JSX), Vite, Tailwind CSS, shadcn/ui, TanStack Query |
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

Load illustrative development data and sign in as `admin@northwind-demo.example` (see [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md#seed-data) for the password and other users).

Without Docker, see [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md) for exact Linux, macOS and Windows PowerShell commands, database setup, migrations and tests.

## Documentation

- [Implementation status](docs/IMPLEMENTATION_STATUS.md)
- [Development setup](docs/DEVELOPMENT_SETUP.md)
- [Database schema](docs/DATABASE_SCHEMA.md)
- [Authentication and security](docs/AUTHENTICATION_AND_SECURITY.md)

The remaining documentation set is written in Phase 9.

## Security and Licensing

Authentication, role-based access control and tenant isolation are implemented (see the security document for details and limits). Do not commit real credentials. Use `.env.example` as a template only.

This repository operates under a multi-tiered commercial licensing structure. Contact `licensing@omniscope.ai` for details. See the `LICENSE` file for the full terms.
