# CAR SALES — Professional Full-Stack Project Specification

> **Audience:** Any AI coding assistant (or developer) tasked with building this project end-to-end.
> **How to use:** Read this entire file first. Then implement **one phase at a time** (Section 17). After each phase, run the phase's acceptance checks before moving on. Never skip security rules (Section 9).
> **Owner:** Fahim (Django backend developer track). Preferred explanation language for conversation: Bengali/English mix (not Banglish). Code, comments, commit messages, and docs: **English**.

---

## 0. Instructions for the AI (READ FIRST)

1. Follow this spec exactly. If something is ambiguous, **ask one concise question** before coding. Do not invent requirements.
2. Work **phase by phase** (Section 17). Do not start the next phase until the current phase's acceptance checklist passes.
3. Do **not** re-output entire files after small fixes. Tell the owner the exact file path and the exact change (owner edits manually) — unless the owner asks for the full file or this is a brand-new file.
4. Keep business logic in `services.py` (not in views/serializers/models). Views stay thin.
5. Every endpoint needs: serializer validation, permission class, tests, and OpenAPI docs (drf-spectacular).
6. Never trust the frontend for money amounts, roles, prices, or payment status.
7. Never commit secrets. All secrets via environment variables (`.env`, never committed).
8. Use `Decimal` for money. Never `float`.
9. Write tests alongside code. Target ≥ 80% backend coverage on `services`, `permissions`, `payments`.
10. Pin dependency versions in requirements files after install.

---

## 1. Project Summary

An online **car dealership** platform (single dealer; only Admin/Staff add cars). Customers browse and search cars, register/login (Email+Password or Google), wishlist cars, request test drives, and **book a car by paying 15% advance online** via **SSLCommerz** (bKash, Nagad, cards, etc.). The remaining 85% is paid at the showroom. Admin/Staff manage inventory, bookings, payments, refunds, and see dashboard stats.

### Locked decisions
| Topic | Decision |
|---|---|
| Architecture | Django REST Framework API + React (Vite) SPA |
| Business model | Single dealership (only Admin/Staff create cars) |
| Payment | SSLCommerz (Bangladesh). Booking amount = **15%** of car price |
| Auth | Email+Password **and** Google Login |
| Database | PostgreSQL |
| Images | Cloudinary (S3-compatible alternative allowed) |
| Roles | `customer`, `staff`, `admin` |
| Deploy | Docker + Nginx (VPS or Render) |
| Currency | BDT (৳) |

### Origin
This replaces an older beginner Django project (`car_sales`, server-rendered templates, SQLite, `Order` via GET request, `quantity` field). **Start a fresh codebase**; do not reuse the old structure. Optionally import old Brand/Car data via a one-off management command (Section 16).

---

## 2. Tech Stack

### Backend
- Python 3.12, Django (latest LTS), Django REST Framework
- `djangorestframework-simplejwt` (+ token blacklist app)
- `django-cors-headers`, `django-filter`, `drf-spectacular`
- `psycopg[binary]` (PostgreSQL), `django-environ` (or `python-dotenv`)
- `celery`, `redis`, `django-celery-beat` (optional)
- `google-auth` (Google ID token verification), `requests`
- `Pillow`, `cloudinary` + `django-cloudinary-storage`
- `argon2-cffi` (password hashing), `whitenoise` (static)
- `gunicorn`, `sentry-sdk`
- Dev/test: `pytest`, `pytest-django`, `pytest-cov`, `factory-boy`, `faker`, `ruff`, `black`, `pip-audit`, `pre-commit`
- PDF invoice: `weasyprint`

### Frontend
- React 18 + Vite + TypeScript (preferred; JS acceptable if owner says so)
- React Router, TanStack Query, Axios
- React Hook Form + Zod
- Tailwind CSS
- `@react-oauth/google` (Google button)
- Recharts (admin charts), react-hot-toast (notifications)
- Vitest + React Testing Library; Playwright (E2E)

### DevOps
- Docker, Docker Compose, Nginx, GitHub Actions, Sentry
- Let's Encrypt (Certbot) for HTTPS in production

---

## 3. System Architecture

```
┌──────────────┐   HTTPS / JSON   ┌────────────────────┐
│ React (Vite) │ ◄──────────────► │ Django + DRF API   │
│ SPA          │  JWT in HttpOnly │ (Gunicorn)         │
└──────────────┘  cookies + CSRF  └──┬─────┬─────┬─────┘
                                     │     │     │
                     ┌───────────────┘     │     └───────────────┐
                     ▼                     ▼                     ▼
              ┌────────────┐        ┌────────────┐        ┌──────────────┐
              │ PostgreSQL │        │   Redis    │        │ SSLCommerz   │
              └────────────┘        │ cache+queue│        │ (IPN/webhook)│
                                    └─────┬──────┘        └──────────────┘
                                          ▼
                                   Celery workers
                          (emails, invoice PDF, expiry sweeper)
        Nginx (reverse proxy, TLS, static)     Cloudinary (images)
```

### Layering rules (backend)
```
urls → views (thin, permissions, throttling)
        → serializers (validation, representation only)
        → services.py (ALL business logic, transactions)
        → selectors.py (read queries, optimized)
        → models.py (data + simple invariants)
```

---

## 4. Repository Structure

```
car-sales/
├── backend/
│   ├── manage.py
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings/
│   │   │   ├── base.py
│   │   │   ├── dev.py
│   │   │   ├── prod.py
│   │   │   └── test.py
│   │   ├── urls.py
│   │   ├── celery.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   ├── apps/
│   │   ├── core/          # abstract models, pagination, exceptions, utils, audit log
│   │   ├── accounts/      # User, Profile, auth, Google login, email verify, reset
│   │   ├── cars/          # Brand, Category, Car, CarImage, Feature, filters
│   │   ├── bookings/      # Booking, state machine, expiry
│   │   ├── payments/      # Payment, SSLCommerz client, IPN, refunds
│   │   ├── engagement/    # Wishlist, TestDriveRequest, Review (advanced)
│   │   └── dashboard/     # admin stats endpoints
│   ├── requirements/{base,dev,prod}.txt
│   ├── pytest.ini
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/            # axios instance, endpoints per domain
│   │   ├── components/     # shared UI
│   │   ├── features/       # auth, cars, bookings, payments, wishlist, admin
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── routes/         # ProtectedRoute, RoleRoute
│   │   ├── store/          # lightweight auth context
│   │   ├── types/
│   │   └── utils/
│   ├── index.html · vite.config.ts · tailwind.config.js
│   ├── Dockerfile
│   └── .env.example
├── nginx/default.conf
├── docker-compose.yml          # dev
├── docker-compose.prod.yml     # prod
├── .github/workflows/{ci.yml,deploy.yml}
├── docs/{ERD.md, API.md, DEPLOYMENT.md, SECURITY.md}
├── .gitignore · .pre-commit-config.yaml · README.md
```

---

## 5. Environment Variables

### backend/.env.example
```
DJANGO_SETTINGS_MODULE=config.settings.dev
DJANGO_SECRET_KEY=change-me
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgres://carsales:carsales@db:5432/carsales
REDIS_URL=redis://redis:6379/0
CORS_ALLOWED_ORIGINS=http://localhost:5173
CSRF_TRUSTED_ORIGINS=http://localhost:5173
FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000

# JWT / cookies
JWT_ACCESS_MINUTES=15
JWT_REFRESH_DAYS=7
COOKIE_SECURE=False        # True in prod
COOKIE_SAMESITE=Lax        # adjust if frontend/backend on different sites

# Google
GOOGLE_CLIENT_ID=

# SSLCommerz
SSLCZ_STORE_ID=
SSLCZ_STORE_PASSWORD=
SSLCZ_IS_SANDBOX=True

# Business
BOOKING_PERCENTAGE=15
BOOKING_PAYMENT_WINDOW_MINUTES=30
REFUND_FULL_WINDOW_HOURS=48

# Email
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
EMAIL_HOST= · EMAIL_PORT= · EMAIL_HOST_USER= · EMAIL_HOST_PASSWORD= · DEFAULT_FROM_EMAIL=

# Media
CLOUDINARY_URL=
SENTRY_DSN=
```

### frontend/.env.example
```
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_GOOGLE_CLIENT_ID=
```

---

## 6. Database Design (PostgreSQL)

All models inherit `core.TimeStampedModel` (`created_at`, `updated_at`). Use soft delete (`is_deleted`, `deleted_at`) for `Car` and `Booking`-related reference data where noted. Use `slug` for public car URLs.

### 6.1 ERD (relationships)
```
User ──1:1── Profile
User ──1:N── Booking ──1:1── Payment (1:N if retries; see 6.9)
Car  ──1:N── Booking
Brand ──1:N── Car ──N:1── Category
Car ──1:N── CarImage
Car ──N:M── Feature
User ──1:N── Wishlist ──N:1── Car
User ──1:N── TestDriveRequest ──N:1── Car
User ──1:N── AuditLog (actor)
```

### 6.2 accounts.User (custom, `AbstractBaseUser` or `AbstractUser`)
Set `AUTH_USER_MODEL = "accounts.User"` **before the first migration**.

| Field | Type | Notes |
|---|---|---|
| id | UUID PK (or BigAuto) | prefer UUID for public exposure safety |
| email | EmailField, unique, indexed | USERNAME_FIELD; store lowercase |
| full_name | CharField(150) | |
| phone | CharField(20), blank | validate BD format `01XXXXXXXXX` / `+8801XXXXXXXXX` |
| role | Choices: `customer`,`staff`,`admin` | default `customer` |
| auth_provider | Choices: `email`,`google` | |
| google_sub | CharField, unique, null | Google stable user id |
| is_verified | Bool | email verified |
| is_active, is_staff, is_superuser | Bool | Django internals; keep `is_staff` in sync with role in admin |
| last_login, date_joined | DateTime | |

Rules: Google users get `set_unusable_password()`. `role` can only be changed by admin.

### 6.3 accounts.Profile (1:1 User, auto-created via service/signal)
`avatar` (Cloudinary image, null), `avatar_url` (for Google picture), `address`, `city`, `bio`.

### 6.4 cars
**Brand:** `name` (unique), `slug` (unique), `logo`, `is_active`.
**Category:** `name` (unique), `slug` (unique) — Sedan, SUV, Hatchback, Pickup, Microbus, etc.
**Feature:** `name` (unique) — AC, ABS, Sunroof, Airbags, Navigation, etc.
**Car:**

| Field | Type | Notes |
|---|---|---|
| id | UUID/BigAuto | |
| brand | FK Brand (PROTECT) | |
| category | FK Category (PROTECT) | |
| title | CharField(200) | e.g. "Toyota Corolla Axio 2019" |
| slug | SlugField unique | auto from title + short id |
| model_year | PositiveSmallInt | validate 1990..current+1 |
| price | Decimal(12,2) | BDT, > 0 |
| fuel_type | Choices: petrol, diesel, octane, hybrid, electric, cng | |
| transmission | Choices: manual, automatic | |
| mileage_km | PositiveInt | |
| engine_cc | PositiveInt, null | |
| color | CharField(40) | |
| condition | Choices: new, used | |
| description | TextField | |
| features | M2M Feature | |
| status | Choices: `available`,`booked`,`sold`,`hidden` | indexed |
| is_featured | Bool | |
| is_deleted, deleted_at | soft delete | |
| created_by | FK User (SET_NULL) | |

Indexes: `(status, is_deleted)`, `price`, `model_year`, `brand`, `category`, `slug`.
**CarImage:** `car` FK (CASCADE), `image`, `alt_text`, `is_primary`, `position`. Constraint: at most one primary per car (partial unique index).
Each Car = one physical unit. **No `quantity` field.**

### 6.5 bookings.Booking
| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| booking_no | CharField unique | format `BK-YYYYMMDD-XXXXXX` |
| user | FK User (PROTECT) | |
| car | FK Car (PROTECT) | |
| status | Choices below | indexed |
| price_snapshot | Decimal(12,2) | car price at booking time |
| booking_percentage | Decimal(5,2) | 15.00 at booking time |
| booking_amount | Decimal(12,2) | price × pct / 100, ROUND_HALF_UP |
| remaining_amount | Decimal(12,2) | price − booking_amount |
| expires_at | DateTime | created_at + 30 min while `pending_payment` |
| confirmed_at, cancelled_at, completed_at | DateTime null | |
| cancel_reason | TextField blank | |
| cancelled_by | FK User null | |
| notes | TextField blank | admin notes |

**Status values:** `pending_payment`, `confirmed`, `cancelled`, `expired`, `completed`.
**DB constraint:** partial unique index → only **one active booking per car**: unique on `car` where `status IN ('pending_payment','confirmed')`.

### 6.6 payments.Payment
| Field | Type | Notes |
|---|---|---|
| id | UUID | |
| booking | FK Booking (PROTECT) | allow retries → 1:N |
| tran_id | CharField unique | our transaction id sent to SSLCommerz |
| amount | Decimal(12,2) | |
| currency | CharField(3) | BDT |
| status | Choices: `initiated`,`paid`,`failed`,`cancelled`,`refund_pending`,`refunded`,`partially_refunded`,`refund_failed` | |
| val_id | CharField null | from IPN/success |
| bank_tran_id | CharField null | needed for refund |
| card_type | CharField null | e.g. BKASH-BKash, VISA |
| store_amount | Decimal null | amount after gateway fee |
| gateway_fee | Decimal null | amount − store_amount |
| refund_amount | Decimal null | |
| refund_ref_id | CharField null | |
| refund_status | CharField null | |
| raw_response | JSONField | last gateway payload (sanitize secrets) |
| paid_at, refunded_at | DateTime null | |

### 6.7 engagement
**Wishlist:** `user`, `car`; unique together (user, car).
**TestDriveRequest:** `user`, `car`, `preferred_date` (future), `preferred_time_slot`, `phone`, `message`, `status` (`pending`,`approved`,`rejected`,`completed`,`cancelled`), `admin_note`.
**Review (advanced):** `user`, `car` or site-level, `rating` 1–5, `comment`, `is_approved`.

### 6.8 core.AuditLog
`actor` FK User null, `action` (str), `target_type`, `target_id`, `metadata` JSON, `ip_address`, `user_agent`, `created_at`. Log: login, failed login, role change, car CRUD, booking status changes, payment events, refunds.

### 6.9 Payment retries
A booking in `pending_payment` may have multiple `Payment` rows (user retries after failure). Only one may end `paid`. Enforce: partial unique index on `booking` where `status='paid'`.

### 6.10 SiteSetting (optional, admin-editable)
Key/value (`booking_percentage`, `payment_window_minutes`, `refund_full_window_hours`). Falls back to env defaults. Cache in Redis.

---

## 7. Authentication & Authorization

### 7.1 Token strategy
- Access JWT: **15 min**; Refresh JWT: **7 days**, **rotation + blacklist** (`ROTATE_REFRESH_TOKENS=True`, `BLACKLIST_AFTER_ROTATION=True`).
- Stored in **HttpOnly, Secure (prod), SameSite** cookies: `access_token`, `refresh_token`. Never in localStorage.
- Implement `CookieJWTAuthentication` (subclass `JWTAuthentication`; read access token from cookie) and **enforce CSRF** for unsafe methods when authenticating via cookie (DRF `SessionAuthentication`-style `enforce_csrf`).
- CSRF: provide `GET /auth/csrf` that sets `csrftoken` cookie; frontend sends `X-CSRFToken` header on POST/PUT/PATCH/DELETE.
- Refresh endpoint reads refresh cookie, rotates both cookies.
- Logout: blacklist refresh token, clear cookies.

### 7.2 Email + Password
- Register → create user (`is_verified=False`) → send verification email (signed token, expires 24h) → `POST /auth/verify-email`.
- Login only allowed for `is_active`; unverified users can log in but **cannot book** until verified (decision: require verified email to book).
- Password reset: `POST /auth/password-reset` (always return 200, no user enumeration) → email link → `POST /auth/password-reset/confirm`.
- Password rules: Django validators (min length 8–10, not common, not numeric-only, not similar to email). Argon2 hasher first in `PASSWORD_HASHERS`.
- Change password: `POST /users/me/change-password` (requires current password).

### 7.3 Google Login (ID token flow)
```
React: @react-oauth/google → credential (ID token)
  → POST /api/v1/auth/google { "id_token": "..." }
Backend:
  1. google.oauth2.id_token.verify_oauth2_token(token, Request(), GOOGLE_CLIENT_ID)
  2. require payload["email_verified"] is True; issuer accounts.google.com
  3. email = payload["email"].lower(); sub = payload["sub"]
  4. user by google_sub → login
     else user by email → link (set google_sub, is_verified=True), login
     else create user (role=customer, auth_provider=google, unusable password,
          is_verified=True, profile.avatar_url=payload["picture"])
  5. issue JWT cookies; return user payload
```
Never accept role/is_staff from client. Log an AuditLog entry.

### 7.4 Roles & permission matrix
| Action | Guest | Customer | Staff | Admin |
|---|:-:|:-:|:-:|:-:|
| View cars/brands/categories | ✅ | ✅ | ✅ | ✅ |
| Wishlist | ❌ | ✅ own | ✅ | ✅ |
| Test drive request | ❌ | ✅ own | ✅ manage | ✅ |
| Create booking / pay | ❌ | ✅ (verified) | ❌ | ❌ |
| View bookings | ❌ | own | all | all |
| Cancel booking | ❌ | own (rules §8.4) | any | any |
| Create/edit/hide cars, images | ❌ | ❌ | ✅ | ✅ |
| Delete car (soft) | ❌ | ❌ | ❌ | ✅ |
| Confirm completion (sold) | ❌ | ❌ | ✅ | ✅ |
| Trigger refund | ❌ | ❌ | ❌ | ✅ |
| Manage users/roles, view audit log, dashboard | ❌ | ❌ | ❌ (dashboard read-only ✅ optional) | ✅ |

Implement permission classes: `IsCustomer`, `IsStaffOrAdmin`, `IsAdmin`, `IsOwnerOrStaff` (object-level). Always filter querysets by owner for customers (prevent IDOR). Return 404 (not 403) for other users' objects.

---

## 8. Core Business Flows

### 8.1 Booking amount calculation (server-side only)
```python
from decimal import Decimal, ROUND_HALF_UP
pct = Decimal(settings.BOOKING_PERCENTAGE)            # 15
booking_amount = (car.price * pct / Decimal(100)).quantize(Decimal("0.01"), ROUND_HALF_UP)
remaining = car.price - booking_amount
```
Example: ৳25,00,000 → booking ৳3,75,000, remaining ৳21,25,000.

### 8.2 Create booking (`bookings.services.create_booking(user, car_id)`)
```
with transaction.atomic():
    car = Car.objects.select_for_update().get(pk=car_id, is_deleted=False)
    assert car.status == "available"        # else 409 CarNotAvailable
    assert user.is_verified                 # else 403
    booking = Booking.create(status="pending_payment", price_snapshot=car.price,
              booking_percentage=pct, booking_amount=..., remaining_amount=...,
              expires_at=now()+30min)
    car.status = "booked"; car.save()       # soft lock
    audit_log(...)
return booking
```
The partial unique index is the final safety net against race conditions.

### 8.3 Payment flow (SSLCommerz)
```
1. POST /payments/initiate {booking_id}
   - booking must belong to user, status=pending_payment, not expired
   - create Payment(status=initiated, tran_id=uuid-based, amount=booking.booking_amount)
   - call SSLCommerz session API → return {"gateway_url": GatewayPageURL}
2. Frontend redirects browser to gateway_url
3. Gateway redirects browser to backend success/fail/cancel URL (POST),
   and ALSO calls ipn_url (server-to-server POST). Both endpoints must be
   csrf_exempt, public, and idempotent.
4. On success callback OR IPN → payments.services.process_gateway_result():
   a. look up Payment by tran_id
   b. call SSLCommerz VALIDATION API with val_id  (never trust POST body alone)
   c. require validation status VALID/VALIDATED, tran_id matches,
      amount == payment.amount, currency == BDT
   d. in transaction.atomic + select_for_update: if payment not already paid:
        payment.status=paid, store val_id, bank_tran_id, card_type, store_amount, fee
        booking.status=confirmed, confirmed_at=now
        (car stays "booked")
        enqueue Celery: send confirmation email + generate invoice PDF
   e. otherwise ignore (idempotent)
5. Backend success/fail/cancel handlers redirect browser to
   FRONTEND_URL/payment/result?status=...&booking=<id>
   (frontend then fetches booking status from API — it must NOT trust query params)
6. fail/cancel: payment.status=failed/cancelled; booking stays pending_payment until expiry
   (user may retry within window)
```
**SSLCommerz technical notes** (verify against the current official docs before coding):
- Sandbox base: `https://sandbox.sslcommerz.com`; live: `https://securepay.sslcommerz.com`.
- Session init: `POST {base}/gwprocess/v4/api.php` (form-encoded) with `store_id, store_passwd, total_amount, currency=BDT, tran_id, success_url, fail_url, cancel_url, ipn_url, cus_name, cus_email, cus_add1, cus_city, cus_country=Bangladesh, cus_phone, shipping_method=NO, product_name, product_category, product_profile=general`. Response contains `status` and `GatewayPageURL`.
- Validation: `GET {base}/validator/api/validationserverAPI.php?val_id=..&store_id=..&store_passwd=..&format=json`.
- Refund: via SSLCommerz refund API using `bank_tran_id`, `refund_amount`, `refund_remarks`, `refe_id`; then poll the refund-query API for status.
- Also verify the `verify_sign` hash if provided, but the validation API is the source of truth.
- Wrap all gateway calls in a `SSLCommerzClient` class (timeouts, retries, error mapping, logging without secrets) so it can be mocked in tests.

### 8.4 Expiry & cancellation
- **Auto-expire:** Celery beat task every minute: bookings `pending_payment` with `expires_at < now()` → `expired`, car → `available`. Also check lazily on read.
- **Customer cancel** (`POST /bookings/{id}/cancel`):
  - `pending_payment` → `cancelled`, car → `available`.
  - `confirmed` and `now - payment.paid_at ≤ 48h` → `cancelled`, mark refund **eligible**: refund = `payment.amount − gateway_fee`; Payment → `refund_pending`; admin approves/triggers (see below). Car → `available`.
  - `confirmed` and > 48h → customer cannot cancel; show message to contact showroom. Admin may cancel with discretion (refund amount chosen by admin).
- **Admin refund** (`POST /admin/payments/{id}/refund {amount, remarks}`): validates amount ≤ paid amount, calls refund API, sets `refunded`/`partially_refunded`/`refund_failed`, audit-logs, emails customer.
- **Completion:** staff marks booking `completed` after showroom payment → car `sold`.

### 8.5 Booking state machine
```
pending_payment ──paid──────────► confirmed ──staff──► completed (car: sold)
      │  └─expiry────► expired        │
      └─cancel──────► cancelled ◄─────┘ (cancel rules §8.4)
```
Reject invalid transitions with a domain exception → HTTP 409.

### 8.6 Emails (Celery)
Verification, password reset, booking confirmed (with invoice PDF: car, total, 15% paid, 85% remaining, booking_no), cancellation/refund, test-drive status changes, booking expiry notice. Use HTML templates with plain-text fallback.

---

## 9. Security Requirements (MANDATORY)

**Auth/session**
- HttpOnly cookies, `Secure` in prod, correct `SameSite`; CSRF enforced for cookie-authenticated unsafe requests.
- Argon2 password hashing; login/register/reset throttled (e.g. 5/min per IP+email); generic error messages.
- Refresh rotation + blacklist; logout invalidates refresh.

**Authorization**
- Object-level permissions everywhere; customers only ever query their own bookings/wishlist/test drives; 404 on foreign objects.
- Role changes admin-only and audit-logged.

**Input/output**
- Validate everything in serializers; Zod on the frontend (never the only line of defense).
- Image upload: allow jpeg/png/webp only, max 3 MB, verify with Pillow, randomize filenames, limit images per car (≤ 5).
- Pagination limits (max page size 50). No unbounded queries.
- Never return internal fields (password, google_sub, raw_response) in public APIs.

**Payment**
- Server-calculated amount only; verify via gateway validation API; match tran_id/amount/currency; idempotent callbacks; store raw response; callbacks are the only way to mark paid.
- `store_passwd` only in env; never logged.

**Concurrency**
- `transaction.atomic` + `select_for_update` for booking, payment confirmation, refunds; DB partial unique indexes as safety net.

**Transport/headers (prod)**
- `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS=31536000` (+ include subdomains/preload when ready), `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_CONTENT_TYPE_NOSNIFF`, `X_FRAME_OPTIONS=DENY`, `SECURE_REFERRER_POLICY`, CSP header (Nginx or middleware), strict `ALLOWED_HOSTS`, CORS allow-list (no wildcard), `DEBUG=False`.

**Operational**
- Secrets only via env/secret manager; `.env` git-ignored.
- Sentry (scrub PII/secrets); structured logging; AuditLog; `pip-audit` + `npm audit` in CI; Dependabot.
- DB backups (daily) + restore test documented.
- Run `python manage.py check --deploy` and fix all warnings before release.
- OWASP Top 10 review checklist in `docs/SECURITY.md`.
- Privacy: collect minimum personal data; provide account deletion/anonymization path (nice-to-have).

---

## 10. REST API Specification (`/api/v1/`)

Conventions: JSON, snake_case, ISO-8601 dates, money as **string decimals** ("375000.00"). Pagination: `?page=&page_size=` → `{count,next,previous,results}`. Errors:
```json
{ "error": { "code": "car_not_available", "message": "…", "details": {} } }
```
Use a custom DRF exception handler for this shape. Document everything via drf-spectacular at `/api/docs/` (Swagger) and `/api/schema/`.

### Auth & users
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | /auth/csrf | any | set CSRF cookie |
| POST | /auth/register | any | email, full_name, phone, password |
| POST | /auth/login | any | sets cookies |
| POST | /auth/google | any | `{id_token}` |
| POST | /auth/refresh | cookie | rotate tokens |
| POST | /auth/logout | auth | blacklist + clear |
| POST | /auth/verify-email | any | `{token}` |
| POST | /auth/resend-verification | auth | throttled |
| POST | /auth/password-reset | any | `{email}` |
| POST | /auth/password-reset/confirm | any | `{token, new_password}` |
| GET/PATCH | /users/me | auth | profile (name, phone, address, avatar) |
| POST | /users/me/change-password | auth | |

### Catalog
| Method | Path | Auth |
|---|---|---|
| GET | /cars | public (hides `hidden`/deleted) |
| GET | /cars/{slug} | public |
| GET | /brands, /categories, /features | public |
| POST/PATCH | /cars, /cars/{id} | staff/admin |
| DELETE | /cars/{id} | admin (soft) |
| POST/DELETE | /cars/{id}/images | staff/admin |
| CRUD | /brands, /categories, /features | staff/admin |

`GET /cars` filters: `brand`, `category`, `fuel_type`, `transmission`, `condition`, `min_price`, `max_price`, `min_year`, `max_year`, `status`, `is_featured`, `search` (title, brand, description), `ordering` (`price`, `-price`, `-created_at`, `model_year`, `mileage_km`).
Use `select_related('brand','category')` + `prefetch_related('images','features')`.

### Bookings & payments
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | /bookings | customer (verified) | `{car_id}` → booking + amounts |
| GET | /bookings | auth | own (customer) / all (staff, filterable) |
| GET | /bookings/{id} | owner/staff | |
| POST | /bookings/{id}/cancel | owner/staff | `{reason}` |
| POST | /bookings/{id}/complete | staff/admin | car → sold |
| POST | /payments/initiate | customer | `{booking_id}` → `{gateway_url}` |
| POST | /payments/success, /fail, /cancel | gateway | csrf_exempt, redirects browser to frontend |
| POST | /payments/ipn | gateway | csrf_exempt, idempotent |
| GET | /payments/{id} | owner/staff | |
| POST | /admin/payments/{id}/refund | admin | `{amount, remarks}` |
| GET | /bookings/{id}/invoice | owner/staff | PDF |

### Engagement
| Method | Path | Auth |
|---|---|---|
| GET/POST | /wishlist | customer |
| DELETE | /wishlist/{car_id} | customer |
| POST/GET | /test-drives | customer (own) |
| PATCH | /test-drives/{id} | staff/admin (status), customer (cancel own) |

### Admin
| Method | Path | Auth |
|---|---|---|
| GET | /admin/dashboard/stats | admin/staff |
| GET | /admin/users, PATCH /admin/users/{id} (role, is_active) | admin |
| GET | /admin/audit-logs | admin |
| GET | /admin/settings, PATCH | admin |

Throttle scopes: `anon` 100/hour, `user` 1000/hour, `auth` 5/min, `payment` 10/min.

---

## 11. Frontend Specification

### Routes
| Path | Page | Access |
|---|---|---|
| `/` | Home: hero, featured cars, brands, search bar | public |
| `/cars` | Listing + filters + sort + pagination (URL-synced query params) | public |
| `/cars/:slug` | Detail: gallery, specs, features, price, **booking breakdown (15% now / 85% later)**, Book Now, Wishlist, Test Drive | public |
| `/login`, `/register` | Email form + **Google button** | guest only |
| `/verify-email`, `/forgot-password`, `/reset-password` | | public |
| `/wishlist` | | customer |
| `/bookings`, `/bookings/:id` | list/detail, status badge, countdown timer for pending, cancel, invoice | customer |
| `/payment/result` | fetches booking from API; shows success/failed/cancelled | customer |
| `/profile` | edit profile, avatar, change password | auth |
| `/test-drives` | | customer |
| `/admin` | Dashboard (stats, charts) | staff/admin |
| `/admin/cars`, `/admin/cars/new`, `/admin/cars/:id` | CRUD + multi-image upload | staff/admin |
| `/admin/bookings` | filter, confirm complete, cancel | staff/admin |
| `/admin/payments` | list, refund | admin |
| `/admin/test-drives` | manage | staff/admin |
| `/admin/users` | role management | admin |
| `*` | 404 | |

### Frontend rules
- Axios instance: `withCredentials: true`, attach `X-CSRFToken`, response interceptor → on 401 call `/auth/refresh` once, then retry; on failure → logout.
- Auth state from `GET /users/me` via TanStack Query; `ProtectedRoute` and `RoleRoute` components.
- Never compute payable amount authoritatively on client (display only; server returns the real values).
- Forms: React Hook Form + Zod; show server field errors.
- UX: skeleton loaders, empty states, error boundaries, toast notifications, responsive (mobile-first), accessible (labels, alt text, focus), lazy-loaded images, code-splitting by route, SEO meta via `react-helmet-async`.
- Currency formatting: `Intl.NumberFormat('en-BD', {style:'currency', currency:'BDT'})`.
- Pending booking page shows a countdown to `expires_at` and a "Pay now" button.

---

## 12. Async Tasks (Celery)

| Task | Trigger |
|---|---|
| `send_verification_email`, `send_password_reset_email` | auth flows |
| `send_booking_confirmation(booking_id)` + invoice PDF | payment success |
| `send_cancellation_email`, `send_refund_email` | cancel/refund |
| `expire_pending_bookings` | beat, every 1 min |
| `send_test_drive_update` | status change |
| `cleanup_old_audit_logs` (optional) | beat, daily |

Tasks must be idempotent and accept IDs (not objects).

---

## 13. DevOps

### Docker Compose (dev) services
`db` (postgres:16), `redis`, `backend` (runserver), `celery_worker`, `celery_beat`, `frontend` (vite dev), optional `mailpit` for local email.

### Production
`nginx` (TLS, gzip, static, proxy `/api` & `/admin` to gunicorn, serve React build), `backend` (gunicorn), `celery_worker`, `celery_beat`, `db`, `redis`. Healthcheck endpoint `GET /api/v1/health` (DB + Redis ping).
Run `collectstatic`, `migrate` on deploy. Use whitenoise or Nginx for static.

### CI (GitHub Actions)
On PR/push: backend (ruff, black --check, pytest with Postgres service, coverage, `manage.py check --deploy`, `pip-audit`), frontend (eslint, tsc, vitest, build, `npm audit`). Optional deploy job on `main` via SSH or platform hook.

### Git workflow
Branches `main` (protected) / `develop` / `feature/*`. Conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`). Small PRs per feature.

---

## 14. Testing Strategy

**Backend (pytest):**
- Unit: services (booking amount rounding, state machine, refund eligibility 48h boundary, Google login linking), permissions.
- API tests: every endpoint — success, validation error, unauthenticated, wrong role, foreign-object access (IDOR).
- Concurrency test: two users booking the same car → exactly one succeeds.
- Payment: mock `SSLCommerzClient`; tests for valid, invalid, amount-mismatch, duplicate IPN (idempotent), validation-API failure.
- Expiry task test; Google token verification mocked.

**Frontend:** component tests (forms, ProtectedRoute), API mock tests.
**E2E (Playwright):** register → verify (mock) → browse → book → sandbox payment result → booking visible; admin adds car.
**Manual QA checklist** in `docs/QA.md` (mobile layout, payment sandbox success/fail/cancel, refund within/after 48h).

---

## 15. Coding Standards

- Python: type hints, ruff + black, docstrings on services, no logic in views, custom exceptions in `core/exceptions.py`.
- Migrations committed; never edit applied migrations; one custom User migration first.
- No N+1: use `select_related/prefetch_related`; add DB indexes listed in Section 6.
- TypeScript strict mode; feature-folder structure; no `any` unless justified.
- Logging via `logging` (no `print`). No secrets or PII in logs.
- README must contain: overview, architecture diagram, setup (Docker and local), env vars, running tests, API docs link, deployment steps, screenshots, demo link.

---

## 16. Legacy Data Import (optional)

Old project fields: `Brand(name)`, `Car(brand,name,image,description,price,quantity)`, `Order(user,car,date_ordered)`, `Profile`. Provide a management command `import_legacy_cars` that reads a JSON/CSV export and creates `Brand`/`Car` rows (title ← name; for `quantity > 1` create one Car per unit or only one, ask owner; default category "Uncategorized", status `available`). Do **not** import old Orders or passwords.

---

## 17. Implementation Roadmap (do in order)

### Phase 0 — Foundation 
- [ ] Monorepo, `.gitignore`, pre-commit, README skeleton
- [ ] Docker Compose (db, redis, backend, frontend)
- [ ] Django project with split settings, env loading, PostgreSQL
- [ ] `core` app: TimeStampedModel, exception handler, pagination, AuditLog
- [ ] drf-spectacular configured; `/api/v1/health`
- [ ] CI pipeline skeleton
**Accept:** `docker compose up` runs everything; health endpoint OK; CI green.

### Phase 1 — Accounts & Auth 
- [ ] Custom User + Profile (first migration)
- [ ] Register, login, logout, refresh (cookie JWT + CSRF), `users/me`
- [ ] Email verification, password reset, change password (console email in dev)
- [ ] **Google login** endpoint
- [ ] Permission classes, throttles, audit logging for auth events
- [ ] Tests (≥ 80% for accounts)
**Accept:** all auth flows pass tests; cookies HttpOnly; refresh rotation + blacklist works; role cannot be self-escalated.

### Phase 2 — Catalog 
- [ ] Brand, Category, Feature, Car, CarImage models + admin
- [ ] Cloudinary upload with validation
- [ ] Car list/detail API with filters, search, ordering, pagination
- [ ] Staff/admin CRUD, soft delete, seed command with realistic sample data
**Accept:** filters verified by tests; no N+1 (assert query counts); Swagger complete.

### Phase 3 — Booking, Payment, Refund 
- [ ] Booking model + constraints, `create_booking`, state machine, expiry task
- [ ] SSLCommerz client + initiate + success/fail/cancel/IPN with validation API
- [ ] Idempotency + concurrency tests
- [ ] Cancel + refund rules (48h), admin refund endpoint
- [ ] Emails + invoice PDF (Celery)
**Accept:** sandbox payment works end-to-end; duplicate IPN safe; two concurrent bookings → one wins; amount tampering rejected.

### Phase 4 — React Frontend 
- [ ] Vite + TS + Tailwind setup, axios, auth context, route guards
- [ ] Auth pages incl. Google button, verify/reset flows
- [ ] Home, listing (filters), detail (booking breakdown)
- [ ] Booking flow + payment redirect + result page, my bookings, cancel, invoice
- [ ] Wishlist, test drive, profile
**Accept:** full customer journey works on mobile & desktop; 401 refresh handled.

### Phase 5 — Admin & Extras 
- [ ] Admin dashboard (stats + charts), car CRUD UI with multi-image upload
- [ ] Bookings/payments/refunds/test-drives/users management UI
- [ ] Optional: car compare, EMI calculator, reviews, dark mode, SEO meta
**Accept:** staff vs admin permissions enforced in UI and API.

### Phase 6 — Hardening 
- [ ] Security checklist (Section 9) fully verified; `check --deploy` clean
- [ ] Dependency audits; load smoke test; Sentry wired
- [ ] E2E tests; QA checklist; docs (API, ERD, SECURITY, DEPLOYMENT)
**Accept:** all checks pass; no high/critical audit findings.

### Phase 7 — Deployment
- [ ] Production compose + Nginx + HTTPS + domain
- [ ] Env secrets set; SSLCommerz switched to live (after sandbox sign-off)
- [ ] Backups, monitoring, CD pipeline
- [ ] README with screenshots + demo video link
**Accept:** live URL working; payment verified in live/sandbox as applicable.

---

## 18. Definition of Done (per feature)
1. Code follows layering rules and standards.
2. Serializer validation + permissions + throttling in place.
3. Tests written and passing; coverage not reduced.
4. OpenAPI docs updated.
5. No secrets in code; security rules in Section 9 respected.
6. Migrations included; lint/type checks pass; CI green.
7. Short note added to README/CHANGELOG if user-visible.

---

## 19. Suggested Prompt Template for Each Phase

```
You are a senior Django/React engineer. Read CAR_SALES_PROJECT_PLAN.md fully.
Implement ONLY Phase <N>: <name>. Follow Sections 0, 9, 15 strictly.
Before coding: list the files you will create/modify and confirm any ambiguity with ONE question.
After coding: show the acceptance checklist with pass/fail, the commands to run tests,
and for later fixes tell me exact file + change instead of re-printing whole files.
```

---

## 20. Open Items for the Owner (defaults assumed)
- Email provider for production (default: SMTP/Gmail app password or Brevo/SendGrid).
- Deployment target (default: VPS with Docker; alternative Render/Railway).
- UI language: English first; Bengali (i18n) as optional enhancement.
- SSLCommerz live merchant account approval is required before going live.
- Business policies shown in UI: booking terms, refund policy (48h rule), privacy policy, terms of service pages must be written before launch.
