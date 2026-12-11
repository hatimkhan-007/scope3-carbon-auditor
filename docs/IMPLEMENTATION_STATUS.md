# OmniScope AI Implementation Status

This document records the real state of the project. It is updated at the end of every phase.

Last updated: Phase 3 (Authentication and Core Database).

## Delivery Plan

The build is delivered in nine phases.

| Phase | Scope | Status |
| --- | --- | --- |
| 1 | Repository audit, foundation repair, implementation plan | Complete |
| 2 | Foundation: backend structure, SQLAlchemy models, Alembic, Vite React app, design system, Docker Compose | Complete |
| 3 | Authentication, tenants, roles, permissions, tenant isolation, reporting entities and periods | Complete |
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
- **React (JavaScript, JSX) and Vite frontend** with Tailwind CSS v4 design tokens (deep green primary, charcoal text, light-gray surfaces), shadcn/ui-style primitives (button, card, badge, input, table, dialog, drawer, dropdown menu, skeleton), and reusable components: page header, KPI card, status badge, data table with sorting and pagination, search input, date range filter, chart card, loading, empty and error states, confirmation dialog.
- **Application shell**: persistent sidebar with the 13 required modules, top bar, breadcrumbs, mobile navigation drawer, module search.
- **API client and TanStack Query** wiring, demonstrated by a live system status panel on the Overview page.
- **Docker Compose** definition for PostgreSQL, backend and frontend, with health checks and a persistent database volume.

### Tests Actually Executed

| Suite | Result |
| --- | --- |
| Backend (`pytest`, real PostgreSQL 16) | 19 passed |
| Frontend (`vitest`) | 21 passed |
| `vite build` (production) | Succeeded |
| `alembic upgrade head`, `downgrade base`, `upgrade head` | Succeeded |
| `alembic check` | No drift |
| Live API and CORS check with `uvicorn` | `/health`, `/db-health`, `/docs`, `/api/v1/system/status` returned expected responses; allowed origin received the CORS header and a foreign origin did not |

A defect found by the tests and fixed in this phase: the `User.roles` relationship was ambiguous because `user_roles` has two foreign keys to `users`.

### Not Executed

- `docker compose up`: Docker was not available in the build environment. The Compose file was only validated as YAML.
- Tests were run against PostgreSQL 16. PostgreSQL 15 is the stated minimum and uses no 16-only features, but it was not tested.

## Phase 3 Summary

The frontend is plain React (JavaScript, JSX). Phase 2 was originally written in TypeScript and was converted to JSX at the project owner's request before Phase 3 began; all Phase 3 frontend code is `.jsx` and `.js`.

### Implemented

**Backend**

- **Authentication** (`/api/v1/auth`): sign-in with an OAuth2 password form, JWT access tokens, rotating single-use refresh tokens with reuse detection, logout, change password, `me`, and optional self-registration (off by default). Passwords use bcrypt. See [AUTHENTICATION_AND_SECURITY.md](AUTHENTICATION_AND_SECURITY.md).
- **Authorization**: 34 permissions, seven system roles per tenant, custom roles, `require_permissions` dependencies.
- **Tenant isolation**: tenant-scoped repositories plus PostgreSQL row-level security (migration `0003`), with requests running as the restricted `omniscope_app` role.
- **Audit events** written for all privileged operations, with a per-tenant SHA-256 hash chain and a verifier.
- **Endpoints**: organization (`/tenant`), users, roles and permissions, reporting entities, reporting periods (list, create, update, status transition, lock). 23 API paths in total.
- **Reporting period lifecycle** engine: Draft, Data Collection, Calculated, Pending Review, Approved, Locked, with per-step permissions, controlled backward moves, and immutability once locked.
- **Consistent error envelope**, pagination, and a login rate limiter.
- **Migrations** `0002` (refresh tokens) and `0003` (row-level security and application role).
- **Development seed script**: `python -m app.seed`.

**Frontend (JSX)**

- Sign-in page with validated form, session restore after reload, silent token refresh (shared between concurrent requests), protected routes, sign-out, and a top bar showing the organization and user.
- **Reporting Periods page**: filterable, paginated list; create dialog with validation; detail drawer with lifecycle stepper; confirmed transitions showing only the actions the backend allows for the user.
- **Settings page**: Organization (rename), Entities (list and create), Users (list, search, create, edit roles, activate and deactivate), Roles and permissions (view, create custom roles, edit custom role permissions). Tabs appear only for permissions the user holds.

### Tests Actually Executed

| Suite | Result |
| --- | --- |
| Backend `pytest` against real PostgreSQL 16 | 138 passed |
| Frontend `vitest` | 74 passed |
| Production `vite build` | Succeeded |
| `alembic check` | No drift |
| Frontend service layer against a live backend (temporary contract test, not committed) | Passed: sign-in, `me`, list and create calls, error mapping, transparent refresh, logout revocation |
| Seed script and live API via `curl` on the development database | Seed, sign-in, `me`, periods, 401 without a token, CORS header all correct |

Backend tests cover password hashing, token validation (expired, tampered, unsigned, wrong key, wrong type), the permission matrix, the period lifecycle rules, rate limiting, every authentication flow, role-based access to each endpoint, tenant isolation through the API and directly in the database (read, update, insert, fail-closed), append-only audit enforcement and tamper detection, error format, and the seed script.

### Not Executed

- `docker compose up`: Docker is unavailable in the build environment. The Compose file is unchanged in Phase 3 and remains untested.
- PostgreSQL 15 (tests ran on 16).
- No test drives a real browser. Frontend behavior is tested with jsdom, plus the live-backend contract check above.

### Defects Found and Fixed During Phase 3

- A method named `list` inside a service class shadowed the built-in `list[...]` type in later annotations. Methods were renamed.
- The user-creation form did not mention a missing role while other fields were invalid. All problems now show together.

## Completed Modules

- Backend foundation, database schema, migrations `0001` to `0003`.
- Authentication, authorization, tenant isolation, audit event writing.
- Organization, users, roles, entities and reporting periods (API and pages).
- Frontend foundation: design system, layout, routing, API client, session handling.

## Partially Completed Modules

- **Reporting period locking.** Locking works (status, time and user are recorded and the period becomes immutable), but the engine version, factor versions and inventory snapshot are not generated yet (Phase 6). Reaching Approved and Locked through the API also needs a Calculated period, which only the calculation engine (Phase 5) can produce, so the full path cannot yet be exercised end to end through the UI. The lifecycle rules themselves are unit-tested.
- **Approvals.** Submitting, approving and rejecting a period change the period's status, but no `approvals` records, comments or approval pages exist yet (Phase 6).
- **Audit trail.** Events are written and verifiable in code. There is no API or page to browse them yet (Phase 6).
- **Supplier accounts.** The supplier role and its restrictions exist, and seeded supplier users can sign in. Record-level scoping and creating supplier users from the interface arrive with the Suppliers module (Phase 4).
- **Settings.** API configuration, reporting preferences and audit settings are listed as "not yet available" and do nothing.
- **Frontend pages.** 10 of the 13 pages are still honest placeholders.
- **Top bar.** Module search works. Notifications are informational until a notification feed exists.

## Pending Modules

Suppliers and materials, data sources and ingestion, emission factors, the calculation engine, activity record and inventory APIs, exceptions, approval records, restatements, evidence storage, notifications, dashboard APIs, exports, the dashboard and remaining pages, and the remaining documentation.

## Known Bugs and Limitations

- The login rate limiter keeps its state in process memory. Several workers need a shared store.
- The refresh token is kept in `sessionStorage` (see the security document for the trade-off).
- Row-level security protects only sessions running as `omniscope_app`; superusers bypass it. The application assumes the role per request, but production should also connect with a non-superuser login.
- Client IP addresses come from the socket peer; proxy headers are not trusted.
- A user's access token stays valid until it expires (60 minutes), although permission and account-status changes apply immediately because permissions are read from the database on every request.
- Seeded users share one published development password.
- Defaults such as `is_active` are applied by the ORM, so raw SQL inserts must provide them.
- The frontend production bundle is a single chunk of roughly 500 kB. Route-level code splitting is planned.
- Users are identified by a globally unique email address, so one person cannot belong to two organizations with the same email.

## Planned Improvements

- `exchange_rates` table for versioned currency conversion (Phase 5).
- Refresh token in an `HttpOnly` cookie.
- Shared rate-limit store.
- Append-only audit events enforced by database controls.
- Hash chaining of audit events for tamper evidence.
