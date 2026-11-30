# Deployment and Operations

Production deployment is a later roadmap phase. This repository currently has
development Docker Compose only; it does not yet include a production Compose
file, Nginx configuration, domain, TLS certificate, or configured live gateway.
Do not expose the development stack to the public internet.

## Development stack

1. Copy `backend/.env.example` to `backend/.env` and set local-only values.
2. From the repository root, run:

   ```powershell
   docker compose up --build
   ```

3. Check `http://localhost:8000/api/v1/health`, API docs at
   `http://localhost:8000/api/docs/`, and the SPA at `http://localhost:5173/`.

## Production settings prerequisites

Set secrets through the platform's secret manager, not a committed `.env`:

- `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, and `REDIS_URL`
- Exact `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`
- SMTP `EMAIL_BACKEND`, `EMAIL_HOST`, credentials, and sender address
- `SENTRY_DSN` to enable Sentry; without it, error events are not sent.
  `SENTRY_ENVIRONMENT` optionally overrides the settings-derived environment.
- SSLCommerz merchant credentials only after sandbox sign-off
- Cloudinary configuration if remote image storage is used

Use `config.settings.prod`, `DEBUG=False`, HTTPS, secure cookies, a strict
allow-list, and a trusted reverse proxy. The production reverse proxy must
serve the built SPA, route API/admin traffic to Gunicorn, set frontend security
headers, and support the payment callback methods. Those deployment resources
are not part of Phase 6.

## Release checks

Run the backend tests and checks, build and test the frontend, then run both
dependency audits. `check --deploy` requires non-secret placeholder values in
local verification and real values in the deployment environment.

```powershell
$env:DJANGO_SECRET_KEY = "use-a-random-secret-outside-this-example"
$env:DJANGO_ALLOWED_HOSTS = "example.test"
$env:CORS_ALLOWED_ORIGINS = "https://example.test"
$env:CSRF_TRUSTED_ORIGINS = "https://example.test"
$env:EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
$env:EMAIL_HOST = "smtp.example.test"
python backend/manage.py check --deploy --settings=config.settings.prod
pip-audit -r backend/requirements/dev.txt
npm --prefix frontend audit
```

For an actual release, apply migrations, collect static files, start Gunicorn
and Celery worker/beat processes, verify readiness, then perform the manual
checks in [QA.md](./QA.md). Never switch SSLCommerz to live until the sandbox
payment and refund scenarios pass.

## Backup and restore runbook

Before launch, choose and document a database backup schedule, retention
period, encryption, and access controls. Periodically restore a backup into an
isolated, non-production database and verify migrations, row counts, and a
health check. Keep the restore evidence with the operations record; do not
restore over the live database as a test.
