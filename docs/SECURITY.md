# Security Checklist

This checklist records code-level controls and the remaining environment-specific
release checks. It is not a substitute for testing the production deployment.

## Authentication and authorization

- [x] Access and refresh JWTs use HttpOnly cookies; production settings force
  secure cookies and configure SameSite.
- [x] Refresh tokens rotate and are blacklisted after rotation; logout
  blacklists the refresh token.
- [x] Cookie-authenticated unsafe methods enforce CSRF.
- [x] Argon2 is the first configured password hasher. Authentication endpoints
  use the `auth` throttle scope.
- [x] Role changes are admin-only and audit-logged. Customer booking, wishlist,
  and test-drive querysets are owner-scoped; tests cover access restrictions.
- [x] Admin payment and user lists require admin access.

## Input, output, and payments

- [x] Request fields are validated by DRF serializers; browser forms use Zod.
- [x] Car image validation checks file type/content, Pillow decoding, 3 MB
  maximum size, and a five-image-per-car limit.
- [x] Pagination is bounded at 50 items.
- [x] Public payment serializers do not expose `raw_response`.
- [x] Payment amounts are server-calculated; callbacks validate transaction ID,
  amount, and currency with SSLCommerz before confirming payment.
- [x] Payment and booking transitions use transactions and row locks; database
  constraints protect active bookings and paid-payment uniqueness.

## Transport and operations

- [x] Production settings require a non-empty secret key, explicit hosts, CORS
  origins, CSRF trusted origins, and SMTP configuration.
- [x] HTTPS redirect, HSTS, secure session/CSRF cookies, content-type
  nosniffing, frame denial, and referrer policy are enabled in production.
- [x] Django responses include a Content Security Policy. The current policy
  permits inline scripts/styles for compatibility; deploy the SPA behind a
  separately tested, stricter edge policy when production Nginx is configured.
- [x] Secrets are environment-based and `.env` files are ignored by Git.
- [x] JSON logs redact common secret assignments, email addresses, and
  Bangladesh phone numbers. Sentry is initialized only when `SENTRY_DSN` is
  configured; request context, user data, extras, and breadcrumbs are removed
  before events are sent, with default PII collection disabled.
- [x] Audit logs are retained for security-relevant actions and are not
  exposed by a public API. They include IP address and user-agent metadata;
  limit database access and define retention before production.
- [x] `pip-audit` and production `npm audit` run in CI; Dependabot checks the
  backend and frontend manifests weekly.
- [x] CI runs Django's deployment checks. The code-level deployment check is
  expected to report no warnings.
- [ ] Production database backup and restore must be exercised against the
  actual deployment and documented in its operations log.
- [ ] Configure a real Sentry DSN and verify a redacted test event in the
  production Sentry project.
- [ ] Verify TLS, headers, CORS, cookies, and payment callbacks against the
  final production host and SSLCommerz account.

## Audit results for this phase

- Backend runtime and development dependencies: no known vulnerabilities
  reported by `pip-audit`.
- Frontend runtime and development dependencies: no known vulnerabilities
  reported by `npm audit`.
- These results describe the audit run for this code change. Repeat both audits
  in CI and immediately before release.
