# Security

This document has two parts: the security controls Custody relies on,
and a record of a real access-control audit performed on this
codebase, including what was found and how it was fixed. The audit
findings are kept here (rather than deleted once fixed) because the
regression tests in `tests/test_security_access_control.py` exist
specifically to keep these bugs from coming back.

## Audit findings and fixes

| # | Issue | Severity | Where | Fix |
|---|-------|----------|-------|-----|
| 1 | `AssetUpdateView` had no role check — any authenticated user could edit any asset (status, assignment, condition, everything) | High | `asset_management/views.py` | Added `AdminRequiredMixin` |
| 2 | `issue_asset` / `return_asset` had no role check — any authenticated user could issue/return any asset to/from anyone | High | `asset_management/views.py` | Added `@admin_required` |
| 3 | `scan_add_asset` had no role check — any authenticated user could create arbitrary asset records via fabricated QR payloads | Medium | `asset_management/views.py` | Added `@admin_required` |
| 4 | `generate_report` had no role check — any authenticated user could export the full inventory/assignment history | Medium | `asset_management/views.py` | Added `@admin_required` |
| 5 | REST API `AssetAssignmentViewSet` allowed any authenticated user to create/return/delete **any** assignment (IDOR) — reads were fine, writes were not gated at all | High | `asset_management/api/views.py` | New `IsAdminForWriteAssignment` permission class: reads stay open to authenticated users, writes require admin |
| 6 | Permission checks called `request.user.profile.is_admin()` directly, which raises `RelatedObjectDoesNotExist` for any user without a profile (e.g. created via fixture/script bypassing the signup signal) | Low | Multiple views | Centralized in `asset_management/permissions.py::user_is_admin()`, uses `getattr(user, 'profile', None)` |
| 7 | CSV export (`generate_report`) wrote raw field values into CSV cells, vulnerable to formula/CSV injection if opened in Excel (`=cmd(...)` in a name/notes field) | Low | `asset_management/views.py` | Added `_csv_safe()` to prefix risky leading characters (`=+-@`) |
| 8 | `.env` (with a real-format secret key) was tracked in git despite `.gitignore` excluding it — likely committed before `.gitignore` was added | Medium | repo root | Removed from repo; `.env.example` is the only tracked template |
| 9 | `mac_address` had no DB-level uniqueness constraint, but `network_scanner` does `Asset.objects.get(mac_address__iexact=...)`, which raises `MultipleObjectsReturned` if two assets share a MAC | Low | `asset_management/models.py` | Added `unique=True` + migration |
| 10 | Dead duplicate of the overdue-assignment check existed in `views.py` alongside the real, actively-used Celery task in `tasks.py` — a maintenance hazard (two implementations that could silently drift) | Low | `asset_management/views.py` | Removed; `tasks.py::check_overdue_assignments` is the single source of truth |
| 11 | `return_asset` was initially locked to admin-only as part of the original fix, which closed the IDOR but also blocked technicians from returning their own assigned equipment - a routine, legitimate action. Found during live UAT. | Medium (functional regression) | `asset_management/views.py`, `asset_management/api/views.py` | Changed to admin-OR-current-assignee: a technician can return equipment assigned to them, but not someone else's. Issuing remains admin-only, since allocation is an admin decision. |
| 12 | `create_demo_data.py` created the `admin` superuser without setting `profile.role = 'ADMIN'`, so the profile defaulted to `'TECH'`. Admin's actual permissions still worked (checks fall back to `is_superuser`), but the UI displayed "Technician" for the admin account, which is misleading. Found during live UAT. | Low (cosmetic/data integrity) | `create_demo_data.py` | Explicitly sets `admin.profile.role = 'ADMIN'` after creating the superuser |
| 13 | Dashboard's "Recent Activity" widget queried `AuditLog.objects.all()` with no role filter, so any logged-in user (including plain technicians) could see every OTHER user's audit trail - logins/logouts, network scans, exports, deletions - straight from the homepage. The dedicated `/audit-logs/` page was correctly restricted to admin/supervisor the whole time; this was an unrestricted back door to the same data. Found during live UAT. | Medium (information disclosure) | `asset_management/views.py::DashboardView` | Non-admin/supervisor users now only see their own activity in this widget; admin/supervisor still see the org-wide feed |

Findings 1-5 were the priority: they're all missing-authorization bugs
where the fix is "check the role before allowing the write," which is
exactly the class of bug that's easy to introduce one view at a time
and easy to miss in review. The permission logic is now centralized in
`asset_management/permissions.py` (one `user_is_admin()` function, one
mixin, one decorator) specifically so future views can't quietly skip
the check the way `AssetUpdateView` originally did.

Every finding above has a corresponding regression test in
`tests/test_security_access_control.py` that reproduces the exact
non-admin path that used to succeed and asserts it's now blocked.

## Security controls

**Confidentiality**
- Secrets loaded from environment variables (`DJANGO_SECRET_KEY` is required - the app refuses to start without it); `.env` is git-ignored.
- `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HSTS all enabled automatically when `DEBUG=False`.
- Passwords hashed with Argon2 (falls back to PBKDF2).

**Integrity**
- All state-changing actions recorded in `AuditLog` (user, action, timestamp, IP).
- CSRF protection on all forms.
- Content-Security-Policy via `django-csp`.
- Role checks centralized (see audit findings above) rather than duplicated per view.

**Availability**
- Dockerized services with health checks (`docker/docker-compose.yml`).
- Celery + `django-celery-beat` for scheduled overdue-asset checks, with retry/backoff on email failures.

**Operational**
- `django-ratelimit` available for auth endpoint throttling.
- CI (`.github/workflows/ci.yml`) runs migrations, `manage.py check`, and the full test suite (including security regression tests) against Postgres on every push/PR.

## Reporting a vulnerability

Open an issue or contact the maintainer directly for anything sensitive
rather than filing it publicly.
