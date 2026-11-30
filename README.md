# Car Sales

A Django REST Framework and React monorepo for a modern car dealership platform.
The legacy Django application is retained at the repository root for reference;
new implementation work lives in `backend/` and `frontend/`.

## Architecture

```text
React/Vite SPA -> Django REST API -> PostgreSQL
                                  -> Redis + Celery
```

## Local setup with Docker

```powershell
if (-not (Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
docker compose up --build
```

Services:
- API: <http://localhost:8000/api/v1/>
- API docs: <http://localhost:8000/api/docs/>
- Health: <http://localhost:8000/api/v1/health>
- Frontend: <http://localhost:5173/>

## Local setup without Docker

Requirements: Python 3.12, Node.js 20+, PostgreSQL 16, Redis 7.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements/dev.txt
if (-not (Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
python backend/manage.py migrate
python backend/manage.py runserver
```

In a second terminal:

```powershell
cd frontend
npm install
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

## Environment

Backend secrets and infrastructure settings are defined in
`backend/.env.example`. Copy it to `backend/.env` for local development. Never
commit `.env` or real credentials.

The frontend reads `VITE_API_BASE_URL` from `frontend/.env` (defaults to
`http://localhost:8000/api/v1`). Google sign-in additionally needs
`VITE_GOOGLE_CLIENT_ID`; leave it blank to hide the Google button.

## Tests

```powershell
python -m pytest -c backend/pytest.ini backend

$env:DJANGO_SECRET_KEY = "replace-with-a-random-production-style-key"
$env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1"
$env:CORS_ALLOWED_ORIGINS = "https://frontend.example.test"
$env:CSRF_TRUSTED_ORIGINS = "https://frontend.example.test"
$env:EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
$env:EMAIL_HOST = "localhost"
python backend/manage.py check --deploy --settings=config.settings.prod

cd frontend
npm test
npm run build
```

## API documentation

- Swagger UI: `/api/docs/`
- OpenAPI schema: `/api/schema/`
- Endpoint and authentication overview: [docs/API.md](./docs/API.md)
- Entity relationship diagram: [docs/ERD.md](./docs/ERD.md)

## Accounts and authentication

The API supports email/password registration and login, Google ID-token login,
email verification, password reset/change, and `GET/PATCH /api/v1/users/me`.
JWT access and rotating refresh tokens are set only in HttpOnly cookies. Before
unsafe requests, fetch `/api/v1/auth/csrf` and send its `csrf_token` value as
`X-CSRFToken`; use `withCredentials` from the SPA. Never store tokens in
browser local storage.

Development email is printed to the backend console. Google sign-in requires
`GOOGLE_CLIENT_ID`; Cloudinary profile image uploads require `CLOUDINARY_URL`.

## Car catalog

The public catalog is available at `/api/v1/cars/`, `/api/v1/brands/`,
`/api/v1/categories/`, and `/api/v1/features/`. Staff and admins can manage
catalog records; only admins can delete cars, which are soft-deleted. Public
car lists include available, booked, and sold vehicles, but omit hidden and
deleted cars. Car list filters include brand, category, fuel type, transmission,
condition, price and year ranges, status, featured flag, search, ordering, and
pagination. Car image uploads accept JPEG, PNG, or WebP up to 3 MB, with at
most five images per car.

Seed sample catalog records after applying migrations:

```powershell
python backend/manage.py seed_catalog
```

## Bookings and payments

Verified customers can reserve an available car with a 15% advance. SSLCommerz
limits a transaction to BDT 500,000, so the advance is capped at that amount
when 15% would be higher; the remaining showroom balance is calculated from
the actual advance. A booking expires after 30 minutes if payment is not
validated. Payment callbacks and IPNs are verified against SSLCommerz before a
booking is confirmed. Customers need a phone number in their profile to start
checkout.

Set `SSLCZ_STORE_ID` and `SSLCZ_STORE_PASSWORD` in `backend/.env` to enable
gateway checkout. Sandbox mode is enabled by default. Celery worker and beat
services send booking/refund emails and expire pending bookings; confirmed
bookings provide an invoice PDF endpoint.

Endpoints include `/api/v1/bookings/`, `/api/v1/payments/initiate/`, and
`/api/v1/admin/payments/{id}/refund/`. Payment details and raw gateway payloads
are not exposed through the public API.

## Customer frontend

The React app provides responsive car search and filters, car details, email and
Google sign-in, email verification and password-reset flows, customer profile
and avatar updates, wishlists, test-drive requests, booking cancellation and
invoice downloads. Payment-result pages always fetch the booking from the API;
gateway query parameters are not treated as proof of payment.

## Staff and admin workspace

Staff and admins can open `/admin` to review dashboard charts, manage cars and
images, update bookings, and process test-drive requests. The admin role
additionally manages users and payment refunds; deleting cars and accessing
payment records are admin-only. The dashboard shows inventory and booking
counts plus gross validated payments (before refunds) and monthly paid totals
for the last 12 months.

The staff dashboard endpoint is `/api/v1/admin/dashboard/stats/`. Admin-only
endpoints include paginated `/api/v1/admin/users/` and `/api/v1/admin/payments/`;
user role and active-state changes are audit-logged. Car image uploads retain
the catalog API limit of five verified JPEG, PNG, or WebP images, up to 3 MB
each. All access restrictions are enforced by the API in addition to the
frontend route guards.

Run frontend checks from the repository root:

```powershell
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run lint
npm --prefix frontend run test:e2e
```

The browser E2E suite runs against the local Vite app and stubs the API/gateway
boundary. See [docs/QA.md](./docs/QA.md) for staging scenarios. The local
low-concurrency load smoke test requires the API and its dependencies to be
running:

```powershell
python scripts/load_smoke.py --base-url http://localhost:8000 `
  --concurrency 5 --duration-seconds 30 --p95-ms 1000
```

## Screenshots and demo

![CarVault homepage](./docs/screenshots/homepage.png)

The screenshot uses mocked catalog data. Capture a fresh production screenshot
after deployment.
- Live site: the Render-generated HTTPS URL is assigned when the Blueprint is
  provisioned.
- Demo video: not supplied yet; add the shareable recording URL after deployment.

## Deployment

The deployment target is Render. Review its estimated service and database
costs, then create the Blueprint from [`render.yaml`](./render.yaml). The
Blueprint uses Render's HTTPS endpoint, a private Django service, managed
PostgreSQL and Key Value, and separate Celery worker/beat services. Render
auto-deploys after the GitHub checks pass. The generated hostname and the
matching allowed-origin values are configured in the Blueprint; update them
if you rename the frontend service or add a custom domain.

Set SMTP and Cloudinary values in the Render environment group before enabling
customer email and image uploads. Sentry and SSLCommerz credentials are also
configured in the Render dashboard, never committed here. SSLCommerz remains
in sandbox mode until its sandbox payment/refund scenarios are signed off.

For self-hosted Docker Compose deployment, copy
[`deploy/env.production.example`](./deploy/env.production.example) to
`.env.production`, fill in secrets locally, point DNS at the server, and follow
the TLS, migration, backup, and restore steps in
[`docs/DEPLOYMENT.md`](./docs/DEPLOYMENT.md). Never commit the production
environment file.

See [docs/SECURITY.md](./docs/SECURITY.md),
[docs/DEPLOYMENT.md](./docs/DEPLOYMENT.md), and
[docs/QA.md](./docs/QA.md) for the security checklist, deployment prerequisites,
backup/restore procedure, and release checks.
