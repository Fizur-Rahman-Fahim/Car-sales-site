# Manual QA and Release Checklist

Use staging accounts and SSLCommerz sandbox credentials. Do not use real
customer data or live payment credentials for these checks.

## Customer journeys

- [ ] Register with a new email, verify from the staging email channel, sign in,
  and confirm the session uses HttpOnly cookies.
- [ ] Try a wrong password and confirm the response does not reveal whether an
  account exists.
- [ ] Browse and search cars; verify filters and pagination on desktop and
  mobile widths.
- [ ] Try a booking as an unverified account and confirm it is rejected.
- [ ] Book as a verified customer, complete a successful sandbox payment, and
  confirm the booking from the API-backed result page.
- [ ] Repeat with sandbox failure and cancellation; verify no failed callback
  confirms a booking.
- [ ] Retry a pending payment and verify duplicate callbacks do not create
  duplicate paid payments.
- [ ] Cancel within and outside the 48-hour refund window; confirm the
  customer-facing outcome.
- [ ] Download the invoice after successful payment.
- [ ] Add/remove wishlist items and request/cancel a test drive.

## Staff and admin

- [ ] Verify staff can manage cars, bookings, and test drives but cannot access
  payment records, refunds, or user management.
- [ ] Verify admins can access payment/user screens and process a sandbox
  refund.
- [ ] Verify API requests, not only hidden UI links, enforce each role.
- [ ] Confirm a staff car update cannot overwrite a booking-managed `booked` or
  `sold` state.

## Deployment and operations

- [ ] Create the Render Blueprint only after reviewing its current service,
  database, and backup costs.
- [ ] Configure production SMTP and Cloudinary values in the secret manager;
  verify email delivery and durable media uploads.
- [ ] Confirm Render deploys from `main` only after CI passes and the public
  HTTPS health check returns 200.
- [ ] Verify the production hostname, CORS/CSRF origins, secure cookies,
  forwarded HTTPS, CSP, HSTS, and admin static files.
- [ ] Confirm migrations and `collectstatic` complete before the API deploy is
  marked healthy.
- [ ] Confirm a Render PostgreSQL backup exists, then restore it to an isolated
  database and record the result.
- [ ] Verify Sentry receives a test error without request bodies, cookies,
  authorization headers, email addresses, or phone numbers.
- [ ] Complete SSLCommerz sandbox checkout, callback, IPN, retry, cancellation,
  and refund scenarios before any live-mode change.
- [ ] Add the deployed URL, UI screenshots, and a shareable demo-video URL to
  the README after they are available.

For self-hosted deployment, additionally:

- [ ] Run `python backend/manage.py check --deploy --settings=config.settings.prod`
  with production-like settings and resolve all warnings.
- [ ] Run `pip-audit -r backend/requirements/dev.txt` and
  `npm --prefix frontend audit`.
- [ ] Schedule `scripts/backup_postgres.sh` and `scripts/renew_tls.sh`; confirm
  off-host encrypted backup copies and alerting.
- [ ] Verify HTTP redirects to HTTPS, the Let's Encrypt challenge path works,
  and certificate renewal reloads Nginx.
- [ ] Check the readiness endpoint separately; it requires both database and
  Redis.

## Browser and load checks

The Playwright E2E suite stubs the API/gateway boundary. It is not a live
SSLCommerz integration test.

```powershell
npm --prefix frontend run test:e2e
```

The local low-concurrency load test sends requests to the public car catalog.
Start the API and its dependencies first:

```powershell
python scripts/load_smoke.py --base-url http://localhost:8000 `
  --concurrency 5 --duration-seconds 30 --p95-ms 1000
```
