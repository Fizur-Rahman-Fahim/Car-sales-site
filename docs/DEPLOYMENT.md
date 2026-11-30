# Deployment and Operations

The configured deployment target is Render. The repository also contains a
self-hosted Docker Compose stack with Nginx and Certbot. Provisioning either
target requires an operator account and production secrets; do not commit
credentials or paste them into source control.

## Render deployment

1. Review current Render service/database pricing and backup retention before
   creating resources. `render.yaml` defines paid web/worker plans and a
   managed database.
2. Connect this repository to Render and create a Blueprint from `render.yaml`
   on `main`. Render auto-deploys only after the repository's CI checks pass.
3. Use the generated `car-sales-web.onrender.com` hostname, or update
   `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`,
   `FRONTEND_URL`, and `BACKEND_URL` in the shared environment group if the
   service name or domain changes. Render terminates TLS and renews its
   certificate for the generated/custom domain.
4. Configure SMTP credentials and `CLOUDINARY_URL` in the Render dashboard.
   The latter is required for durable car/profile image uploads; container
   filesystems are not a persistent media store.
5. Add `SENTRY_DSN` when a Sentry project is ready. Set sandbox SSLCommerz
   credentials in the dashboard and keep `SSLCZ_IS_SANDBOX=True` until sandbox
   payment and refund flows pass. Only switch to live after owner sign-off.
6. Confirm the `/api/v1/health` check is green, then follow
   [QA.md](./QA.md). Record the resulting Render URL after the first successful
   deploy. No live URL or demo-video URL is committed in this repository yet.

The Blueprint includes a private API service, a public Nginx SPA/proxy service,
PostgreSQL, Redis-compatible Key Value, Celery worker, and Celery beat. Database
migrations and `collectstatic` run in the API service's pre-deploy command.
Keep the API private; the public Nginx service proxies `/api/`, `/admin/`,
`/static/`, and `/media/` to it.

## Self-hosted Docker Compose

### Prepare secrets and DNS

1. Install Docker Engine and the Docker Compose plugin on a Linux host. Allow
   inbound TCP 80/443 and point the domain's DNS A/AAAA records to that host.
2. Copy `deploy/env.production.example` to `.env.production`. Set a unique
   `DJANGO_SECRET_KEY`, explicit domain/origins, SMTP values, and random
   alphanumeric `POSTGRES_PASSWORD` and `REDIS_PASSWORD` values. Keep
   `SSLCZ_IS_SANDBOX=True` until sandbox sign-off. Set `CLOUDINARY_URL` for
   durable media uploads.
3. Restrict `.env.production` to the deployment operator (`chmod 600
   .env.production`). The repository `.gitignore` excludes it.

### Obtain TLS and deploy

Issue the initial Let's Encrypt certificate while nothing else is bound to
port 80:

```bash
export DOMAIN=example.com
export CERTBOT_EMAIL=ops@example.com
./scripts/issue_tls.sh
```

Apply migrations and static assets, then start the production services:

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml run --rm backend python manage.py migrate --noinput
docker compose --env-file .env.production -f docker-compose.prod.yml run --rm backend python manage.py collectstatic --noinput
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build
docker compose --env-file .env.production -f docker-compose.prod.yml ps
```

Only Nginx publishes host ports. PostgreSQL and Redis remain on the internal
Compose network. Nginx serves the SPA, proxies the API/admin/media/static paths,
redirects HTTP to HTTPS, and serves the certificate challenge path.

Schedule certificate renewal and database backups on the host. For example,
after setting absolute paths in the crontab:

```cron
17 3 * * * /srv/carsales/scripts/renew_tls.sh
0 2 * * * BACKUP_DIR=/srv/carsales-backups RETENTION_DAYS=14 /srv/carsales/scripts/backup_postgres.sh
```

`backup_postgres.sh` creates and verifies compressed PostgreSQL and media
archives; store copies off-host with restricted access and encryption. Monitor
the backup job and alert on non-zero exit status. The repository script does
not upload backups to a cloud bucket.

## Backup and restore

Render's managed PostgreSQL backups and retention depend on the selected plan;
verify them in the Render dashboard and perform a restore test to a separate
database before release. For self-hosted Compose, run `backup_postgres.sh`
daily and copy the resulting archive off-host.

To exercise a restore, copy `.env.production` to `.env.restore`, change its
database name/user/password to isolated values, and run with both archives:

```bash
RESTORE_CONFIRM=I_VERIFIED_THIS_IS_AN_ISOLATED_DATABASE \
  RESTORE_ENV_FILE=.env.restore \
  ./scripts/restore_postgres.sh \
    backups/carsales-YYYYMMDDTHHMMSSZ.dump.gz \
    backups/carsales-YYYYMMDDTHHMMSSZ-media.tar.gz
```

The restore script uses a separate Compose project and volume named
`carsales-restore`; it refuses to run without the explicit confirmation. Check
the restored database and application health, record the result, and remove
the isolated resources only after retaining the evidence.

Render deployments should use Cloudinary for persistent media. The Compose
backup scripts do not back up a Render disk or Cloudinary account.

## Release checks

```powershell
python -m pytest -c backend/pytest.ini backend
$env:DJANGO_SECRET_KEY = "use-a-random-secret-outside-this-example"
$env:DJANGO_ALLOWED_HOSTS = "example.test"
$env:CORS_ALLOWED_ORIGINS = "https://example.test"
$env:CSRF_TRUSTED_ORIGINS = "https://example.test"
$env:EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
$env:EMAIL_HOST = "smtp.example.test"
python backend/manage.py check --deploy --settings=config.settings.prod
pip-audit -r backend/requirements/dev.txt
npm --prefix frontend audit
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run test:e2e
npm --prefix frontend run build
```

Before switching SSLCommerz to live, complete and record sandbox checkout,
callback, retry, cancellation, and refund tests. Verify the deployed Sentry
project receives a redacted test event. Confirm Render/Docker health, HTTPS
headers, backups, restore evidence, email delivery, and media persistence.
