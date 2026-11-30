# Manual QA and Release Checklist

Use a staging environment with test accounts and SSLCommerz sandbox credentials.
Do not use real customer data or live payment credentials for these checks.

## Customer journeys

- [ ] Register with a new email, verify from the development/staging email
  channel, sign in, and confirm the session uses HttpOnly cookies.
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

## Operations and security

- [ ] Run `python backend/manage.py check --deploy --settings=config.settings.prod`
  with staging configuration and resolve all warnings.
- [ ] Run `pip-audit -r backend/requirements/dev.txt` and
  `npm --prefix frontend audit`.
- [ ] Run `npm --prefix frontend run test:e2e`.
- [ ] Run the local load smoke test after starting the API:

  ```powershell
  python scripts/load_smoke.py --base-url http://localhost:8000 `
    --concurrency 5 --duration-seconds 30 --p95-ms 1000
  ```

  It requests the public car catalog endpoint; check the readiness endpoint
  separately because it also requires Redis.

- [ ] Verify Sentry receives a test error without request bodies, cookies,
  authorization headers, email addresses, or phone numbers.
- [ ] Verify TLS, HSTS, CSP, CORS, CSRF, secure cookies, and health checks
  through the production proxy.
- [ ] Restore a database backup into an isolated database and record the
  outcome.
