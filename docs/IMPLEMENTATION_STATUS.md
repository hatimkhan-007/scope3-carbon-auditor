# OmniScope AI Implementation Status

This document records the real state of the project. It is updated at the end of every phase.

Last updated: Phase 2 (Foundation).

## Delivery Plan

The build is delivered in nine phases.

| Phase | Scope | Status |
| --- | --- | --- |
| 1 | Repository audit, foundation repair, implementation plan | Complete |
| 2 | Foundation: backend structure, SQLAlchemy models, Alembic, Vite React app, design system, Docker Compose | Complete |
| 3 | Authentication, tenants, roles, permissions, tenant isolation, reporting entities and periods | Pending |
| 4 | Dashboard, suppliers, data sources, activity records, emission factors, inventory, categories | Pending |
| 5 | Calculation engine: methods, unit conversion, factor selection, validation, lineage | Pending |
| 6 | Exceptions, approvals, audit events, period locking, restatements | Pending |
| 7 | Reporting: analytics, charts, CSV, Excel, PDF and JSON exports | Pending |
| 8 | Testing and quality assurance across backend and frontend | Pending |
| 9 | Complete documentation set and README finalization | Pending |

## Phase 1 Audit Findings

Source inspected: the repository archive and `OmniScope_AI_Documentation.docx`.

### Existing Implementation

| File | Content |
| --- | --- |
| `backend/app/config.py` | Pydantic settings class |
| `backend/app/database.py` | SQLAlchemy engine, session factory, `get_db` dependency |
| `backend/app/main.py` | FastAPI app with `/`, `/health`, `/db-health` |
| `backend/app/models/tenant.py` | `Tenant` model |
| `backend/app/schemas/tenant.py` | `TenantCreate` and `TenantResponse` schemas |
| `backend/requirements.txt` | Dependency pins |

### Defects Found and Resolved in Phase 1

| Defect | Resolution |
| --- | --- |
| `requirements.txt` was UTF-16 encoded with CRLF line endings, which breaks `pip` on many systems | Re-encoded as UTF-8 with LF line endings |
| Required dependencies were missing: Alembic, Pandas, openpyxl, python-multipart, JWT, password hashing, report generation, pytest, httpx | Added with resolved, installable versions |
| `Database_URL` setting name did not match the documented `DATABASE_URL` convention and had no default, so the app crashed on import without an environment file | Renamed to `database_url`, added documented settings and safe development defaults |
| `TenantResponse` was accidentally nested inside `TenantCreate`, so it could not be imported | Moved to module level |
| `Base` used the legacy `declarative_base()` and the model used legacy `Column` style | Migrated to SQLAlchemy 2.x `DeclarativeBase` and `Mapped` typing |
| `/db-health` returned HTTP 200 when the database was down | Now returns HTTP 503 on failure |
| No CORS configuration | Added origin allow-list from settings |
| README referenced Next.js, a non-existent `app/engines/GHG_protocol_core.py`, a truncated URL (`http://127.0.0`) and a wrong `uvicorn main:app` target | Rewritten to match the actual repository and the required React and Vite stack |
| No `.env.example` | Added |

### Conflicts Between the DOCX Specification and the Build Brief

The build brief takes precedence. Decisions made:

| Topic | DOCX | Decision |
| --- | --- | --- |
| Frontend framework | Next.js | React with Vite (single-page app), as required by the brief |
| Frontend dev port | 3000 | 5173 (Vite default) |
| Auth endpoint | `/auth/token` | `/api/v1/auth/token` for consistent versioning |
| Layout of `ingestion`, `auth`, `audit`, `reporting` packages | Separate top-level packages | Brief layout used: `services`, `repositories`, `engines`, `integrations` |
| SSO, SAML, Kafka, Parquet, XBRL, live ERP connectors | Described as features | Out of scope for this build. Only CSV and Excel ingestion will be implemented. ERP source registration will be a metadata record, not a live connector |

### Verification Performed in Phase 1

Actually executed:

- Dependency installation from the repaired `requirements.txt` into a clean virtual environment: succeeded.
- Import of config, database, model and schema modules: succeeded.
- `GET /health` through the FastAPI test client: returned `{"status": "healthy"}`.
- `GET /db-health` with no PostgreSQL available: returned HTTP 503, as designed.

Not yet executed (nothing to run yet): automated test suite, Alembic migrations, frontend build, Docker Compose. No PostgreSQL server was available in the audit environment, so the live database connection has not been verified.

## Phase 2 Summary

### Implemented

- **Backend structure** following the required layout (`api/v1`, `core`, `models`, `schemas`, `services`, `repositories`, `engines`, `integrations`, `utils`, `dependencies.py`). Only the system status endpoint exists; the services, repositories and engines packages are empty placeholders.
- **24 SQLAlchemy 2.x models** covering the 23 required tables plus the `role_permissions` join table. Includes UUID keys, tenant ownership, foreign keys, unique and check constraints, and the required indexes. See [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md).
- **Alembic** configured, with initial migration `0001` generated from the models and verified for upgrade, downgrade, re-upgrade and zero drift (`alembic check`).
- **Audit immutability at the database level**: triggers reject UPDATE, DELETE and TRUNCATE on `audit_events`.
- **React, TypeScript and Vite frontend** with Tailwind CSS v4 design tokens (deep green primary, charcoal text, light-gray surfaces), shadcn/ui-style primitives (button, card, badge, input, table, dialog, drawer, dropdown menu, skeleton), and reusable components: page header, KPI card, status badge, data table with sorting and pagination, search input, date range filter, chart card, loading, empty and error states, confirmation dialog.
- **Application shell**: persistent sidebar with the 13 required modules, top bar, breadcrumbs, mobile navigation drawer, module search.
- **API client and TanStack Query** wiring, demonstrated by a live system status panel on the Overview page.
- **Docker Compose** definition for PostgreSQL, backend and frontend, with health checks and a persistent database volume.

### Tests Actually Executed

| Suite | Result |
| --- | --- |
| Backend (`pytest`, real PostgreSQL 16) | 19 passed |
| Frontend (`vitest`) | 21 passed |
| `tsc --noEmit` | No errors |
| `vite build` (production) | Succeeded |
| `alembic upgrade head`, `downgrade base`, `upgrade head` | Succeeded |
| `alembic check` | No drift |
| Live API and CORS check with `uvicorn` | `/health`, `/db-health`, `/docs`, `/api/v1/system/status` returned expected responses; allowed origin received the CORS header and a foreign origin did not |

A defect found by the tests and fixed in this phase: the `User.roles` relationship was ambiguous because `user_roles` has two foreign keys to `users`.

### Not Executed

- `docker compose up`: Docker was not available in the build environment. The Compose file was only validated as YAML.
- Tests were run against PostgreSQL 16. PostgreSQL 15 is the stated minimum and uses no 16-only features, but it was not tested.

## Completed Modules

- Backend foundation: settings, database session, health endpoints, CORS, system status endpoint.
- Database schema and migration `0001`.
- Frontend foundation: design system, layout, routing, API client.

## Partially Completed Modules

- **Frontend pages.** All 13 routes exist. Overview shows real system status and the delivery plan. The other 12 pages are honest placeholders that state they are not implemented and list planned capabilities. They show no data.
- **Top bar.** Module search works. The organization selector, notifications and user menu are informational only until authentication exists in Phase 3.

## Pending Modules

Authentication and RBAC, tenant-scoped queries and row-level security, reporting period APIs, suppliers, materials, data sources and ingestion, emission factors, calculation engine, activity record APIs, exceptions, approvals, audit event writing, disclosures, restatements, evidence storage abstraction, notifications, dashboard APIs, exports, the real content of all frontend pages, seed script, and the remaining documentation.

## Known Bugs and Limitations

- The schema has no row-level security policies yet. Tenant isolation is not enforced by any API, because no tenant-scoped API exists.
- Audit events are append-only at the database level, but nothing writes them yet.
- Defaults such as `is_active` are applied by the ORM, so raw SQL inserts must provide them.
- The frontend production bundle is a single 490 kB chunk. Route-level code splitting is planned.
- The default `SECRET_KEY` is a development placeholder and must be replaced outside development.

## Planned Improvements

- PostgreSQL row-level security as an additional tenant isolation layer (Phase 3).
- `refresh_tokens` and `exchange_rates` tables via migrations `0002` and later.
- Append-only audit events enforced by database controls.
- Hash chaining of audit events for tamper evidence.
