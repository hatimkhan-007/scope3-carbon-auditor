# Authentication and Security

This document describes what is implemented as of Phase 3. Items marked **planned** do not exist yet.

## Overview

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI
    participant D as PostgreSQL
    B->>A: POST /api/v1/auth/token (email, password)
    A->>D: look up user (trusted bypass context)
    A-->>B: access token (60 min) + refresh token
    B->>A: GET /api/v1/... Authorization: Bearer access
    A->>A: verify signature, expiry, issuer, type
    A->>D: SET LOCAL ROLE omniscope_app, app.current_tenant = tid
    A->>D: load user, roles, permissions
    A-->>B: response
    B->>A: POST /api/v1/auth/refresh (when access token expires)
    A-->>B: new access + new refresh token (old one is now spent)
```

## Passwords

- Hashed with **bcrypt** (cost 12 by default, `BCRYPT_ROUNDS`). Plaintext passwords are never stored or logged.
- The password is pre-hashed with SHA-256 before bcrypt, because bcrypt silently ignores everything after 72 bytes. Long passphrases therefore stay fully significant.
- Policy: at least 12 characters and at least three of lowercase, uppercase, digit and symbol. Enforced for registration, user creation and password change.
- Sign-in spends the same time for unknown emails as for wrong passwords, and returns the same message, so accounts cannot be discovered through the login form.

## Tokens

| Token | Lifetime | Format | Stored |
| --- | --- | --- | --- |
| Access | 60 minutes (`ACCESS_TOKEN_EXPIRE_MINUTES`) | JWT, HS256, claims `sub`, `tid`, `type=access`, `iss`, `iat`, `exp`, `jti` | Not stored. Verified by signature. |
| Refresh | 7 days (`REFRESH_TOKEN_EXPIRE_DAYS`) | 48 random bytes, URL-safe | Only its SHA-256 hash, in `refresh_tokens` |

- Access tokens are rejected when expired, tampered with, signed with another key, unsigned (`alg=none`), issued by another issuer, or of the wrong type.
- The user's roles and permissions are read from the database on **every request**, not from the token. Deactivating a user, or changing a role, takes effect immediately.
- **Refresh tokens rotate.** Each refresh invalidates the presented token and issues a new one in the same *family*.
- **Reuse detection.** If an already-used refresh token is presented again, the whole family is revoked and an `auth.refresh_reuse_detected` audit event is written. This limits the damage from a stolen token.
- Logging out revokes the session family. Changing a password revokes every refresh token of that user.
- In non-development environments the application refuses to start with the default or a short (`< 32` characters) `SECRET_KEY`.

### Where the browser keeps tokens

The access token lives only in JavaScript memory. The refresh token is kept in `sessionStorage`, which survives a page reload but is cleared when the tab closes. This is a trade-off: any script running on the page could read it, so the application must stay free of cross-site scripting. Moving the refresh token to an `HttpOnly`, `SameSite` cookie (with CSRF protection) is a **planned** hardening step.

## Authorization

Permissions are fine-grained codes such as `periods:approve`, defined in `backend/app/core/permissions.py` (34 today). Each tenant has seven system roles created automatically; roles are rows in the database that map to permissions.

| Role | Intent |
| --- | --- |
| Viewer | Read-only access to inventory, results and reports |
| Analyst | Loads data, runs calculations, resolves exceptions, submits for review |
| Supplier | External account limited to its own records and evidence |
| Sustainability Lead | Everything an analyst does, plus approving periods and factors, locking periods, managing entities |
| Auditor | Read-only access including the audit trail and evidence |
| Administrator | All permissions, including users, roles and settings |
| System Service | Non-interactive account for ingestion and calculation jobs |

Segregation of duties is built in: analysts can **submit** a period but only the Sustainability Lead and Administrator hold `periods:approve` and `periods:lock`. The exact grants are asserted by `backend/tests/unit/test_permissions.py`.

Endpoints declare what they need with `require_permissions(...)`. System roles cannot be edited. Administrators can create **custom roles** from any combination of permissions. Safeguards: an organization must always keep at least one active administrator, and users cannot deactivate themselves.

The frontend hides controls the user cannot use (the `Can` component), but this is only a convenience. The backend checks every request.

### Supplier accounts

A supplier user is linked to exactly one supplier record and may not hold any other role. Their role grants no access to users, roles, entities or reporting periods; the tests assert this. Record-level restriction ("only my supplier's data") is enforced as the supplier-facing modules are built in Phase 4.

## Tenant isolation

Two independent layers:

1. **Application layer.** Every repository query filters by the caller's `tenant_id`, taken from the verified token and re-checked against the user record. Looking up a record that belongs to another tenant returns `404`, indistinguishable from a record that does not exist.
2. **Database layer.** PostgreSQL row-level security (migration `0003`). Each request runs as the restricted `omniscope_app` role with `app.current_tenant` set. A query that forgets its tenant filter still cannot see another tenant's rows, and sees nothing at all if no tenant is set. See [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md#row-level-security) for the policies and their limits.

Tests in `backend/tests/integration/test_tenant_isolation.py` exercise both layers, including cross-tenant reads, updates, inserts and the fail-closed behaviour.

## Audit protection

- Privileged operations write an audit event: sign-in, failed sign-in (for known accounts), refresh-token reuse, logout, password change, tenant registration and rename, user creation, changes and role changes, role creation and permission changes, entity creation and changes, and every reporting period creation, edit, status change and lock. Events record the actor, role, timestamp, IP address, and previous and new values.
- Audit events are **append-only** at three levels: the API offers no way to change them; the application database role has no `UPDATE`, `DELETE` or `TRUNCATE` privilege; and database triggers reject those statements even for a superuser (the trigger would have to be disabled first).
- **Tamper evidence.** Each tenant has a hash chain: every event stores the previous event's hash and its own SHA-256. `AuditService.verify_chain` detects an edited or deleted event. Tests show that tampering with a row, or deleting one, is detected even when the trigger is bypassed.
- Failed sign-ins are committed even though the request fails.
- **Not yet built:** the audit trail API and page (Phase 6).

## Other protections

| Control | Status |
| --- | --- |
| Input validation with Pydantic on every request body and query parameter | Implemented |
| One consistent error envelope that never leaks internals (`500` returns a generic message) | Implemented |
| CORS restricted to `CORS_ORIGINS` | Implemented |
| Login rate limiting: 5 failures per 15 minutes per client address and email, `429` with `Retry-After` | Implemented. State is **per process**: with several workers, use a shared store such as Redis (**planned**). |
| Self-registration | Implemented but **disabled by default** (`ALLOW_SELF_REGISTRATION=false`) |
| Client address recorded from the socket peer | `X-Forwarded-For` is deliberately not trusted. Behind a reverse proxy, configure the ASGI server's proxy headers. |
| Secrets only from environment variables; `.env` is git-ignored | Implemented |
| Upload and evidence file protection | **Planned** (Phase 4, with storage abstraction) |
| TLS | Provided by the reverse proxy; see the deployment guide (Phase 9) |
| Single sign-on, multi-factor authentication | Not planned for this build |

## Seed credentials

`python -m app.seed` creates an **illustrative** organization for local development. Every seeded user shares one published password, so the script refuses to run unless `APP_ENV` is `development` or `test`. Never run it against a real environment.

## Reporting a security problem

This is a development repository. Report suspected vulnerabilities privately to the project maintainers rather than opening a public issue.
