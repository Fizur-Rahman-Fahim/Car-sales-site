# API Reference

The versioned API is rooted at `/api/v1/`. The generated OpenAPI schema and
Swagger UI are the authoritative source for request and response schemas:

- OpenAPI: `/api/schema/`
- Swagger UI: `/api/docs/`

Unless noted otherwise, endpoints accept and return JSON. List endpoints use
`page` and `page_size` and return `{count, next, previous, results}`. The
maximum page size is 50. Money values are decimal strings in BDT. Errors use
the API error envelope `{error: {code, message, details}}`.

## Authentication

JWT access and refresh tokens are set in HttpOnly cookies. Unsafe requests
authenticated by cookie must first obtain a CSRF token and send it in
`X-CSRFToken`. The frontend Axios client handles this automatically.

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/auth/csrf` | Public | Set the CSRF cookie and return its token |
| POST | `/auth/register` | Public | Create an email/password account |
| POST | `/auth/login` | Public, throttled | Sign in |
| POST | `/auth/google` | Public | Verify a Google ID token and sign in |
| POST | `/auth/refresh` | Refresh cookie | Rotate the refresh token |
| POST | `/auth/logout` | Authenticated | Blacklist refresh token and clear cookies |
| POST | `/auth/verify-email` | Public | Verify an email using its signed token |
| POST | `/auth/resend-verification` | Authenticated, throttled | Resend verification email |
| POST | `/auth/password-reset` | Public, throttled | Request a password reset |
| POST | `/auth/password-reset/confirm` | Public, throttled | Set a password using a reset token |
| GET, PATCH | `/users/me` | Authenticated | Read or update the current profile |
| POST | `/users/me/change-password` | Authenticated, throttled | Change the current password |

## Catalog

| Methods | Path | Access | Purpose |
|---|---|---|---|
| GET | `/cars/` | Public | List cars |
| GET | `/cars/{slug}/` | Public | Retrieve a car |
| POST, PATCH | `/cars/`, `/cars/{slug}/` | Staff/admin | Create or update cars |
| DELETE | `/cars/{slug}/` | Admin | Soft-delete a car |
| POST, DELETE | `/cars/{slug}/images/`, `/cars/{slug}/images/{image_id}/` | Staff/admin | Manage car images |
| GET, POST | `/brands/`, `/categories/`, `/features/` | Public read; staff/admin write | Browse or manage catalog reference data |

Car lists support `brand`, `category`, `fuel_type`, `transmission`,
`condition`, `min_price`, `max_price`, `min_year`, `max_year`, `status`,
`is_featured`, `search`, and `ordering`. Pagination and filtering are documented
in the generated schema. Public catalog responses omit hidden and deleted cars.

## Bookings

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/bookings/` | Verified customer | Create a booking for an available car |
| GET | `/bookings/` | Authenticated | List own bookings; staff/admin can list all |
| GET | `/bookings/{id}/` | Owner or staff/admin | Retrieve a booking |
| POST | `/bookings/{id}/cancel/` | Owner or staff/admin | Cancel a booking under the cancellation rules |
| POST | `/bookings/{id}/complete/` | Staff/admin | Mark a confirmed booking completed |
| GET | `/bookings/{id}/invoice/` | Owner or staff/admin | Download the paid booking invoice PDF |

The booking amount and expiration are calculated by the server. Customers see
only their own bookings; cross-account access is returned as not found.

## Payments

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/payments/initiate/` | Customer | Start gateway checkout for an owned booking |
| GET | `/payments/{id}/` | Owner or staff/admin | Retrieve a payment without raw gateway payloads |
| POST | `/payments/success/`, `/payments/fail/`, `/payments/cancel/` | Gateway callback | Process browser callbacks and redirect to the SPA |
| POST | `/payments/ipn/` | Gateway callback | Process the server-to-server notification |
| GET | `/admin/payments/` | Admin | List payments |
| POST | `/admin/payments/{id}/refund/` | Admin | Initiate or poll a refund |

Gateway callbacks are public and idempotent. A payment is marked paid only
after server-side gateway validation of transaction ID, amount, and currency.
The API never returns `raw_response`.

## Engagement and administration

| Methods | Path | Access | Purpose |
|---|---|---|---|
| GET, POST | `/wishlist/` | Customer | List or add wishlist cars |
| DELETE | `/wishlist/{car_id}/` | Customer | Remove a wishlist car |
| GET, POST | `/test-drives/` | Customer-owned; staff/admin can list all | List or request a test drive |
| PATCH | `/test-drives/{id}/` | Owner can cancel; staff/admin can manage | Update a test-drive request |
| GET | `/admin/dashboard/stats/` | Staff/admin | Read dashboard metrics |
| GET | `/admin/users/` | Admin | List users |
| PATCH | `/admin/users/{id}/` | Admin | Update role or active state; changes are audit-logged |
| GET | `/health` | Public | Check database and Redis readiness |

Audit-log and site-settings APIs are not part of the current implementation.
