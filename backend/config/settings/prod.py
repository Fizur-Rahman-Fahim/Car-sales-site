import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be configured in production.")
production_allowed_hosts = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]
if not production_allowed_hosts or "*" in production_allowed_hosts:
    raise ImproperlyConfigured(
        "DJANGO_ALLOWED_HOSTS must contain explicit production hosts."
    )
ALLOWED_HOSTS = production_allowed_hosts
if not os.environ.get("CORS_ALLOWED_ORIGINS"):
    raise ImproperlyConfigured("CORS_ALLOWED_ORIGINS must be configured in production.")
if not os.environ.get("CSRF_TRUSTED_ORIGINS"):
    raise ImproperlyConfigured("CSRF_TRUSTED_ORIGINS must be configured in production.")
production_email_backend = os.environ.get(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend",
)
if production_email_backend.endswith("console.EmailBackend") or not os.environ.get(
    "EMAIL_HOST"
):
    raise ImproperlyConfigured(
        "Production requires a configured SMTP email backend and host."
    )
COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
