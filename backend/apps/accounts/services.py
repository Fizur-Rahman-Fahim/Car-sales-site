"""Business operations for account lifecycle and authentication."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.http import HttpRequest
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from rest_framework.exceptions import AuthenticationFailed, NotFound
from rest_framework.exceptions import ValidationError as APIValidationError
from rest_framework.request import Request as APIRequest

from apps.core.models import AuditLog

User = get_user_model()
EMAIL_TOKEN_SALT = "accounts.email-verification"
RESET_TOKEN_SALT = "accounts.password-reset"
EMAIL_TOKEN_MAX_AGE = 60 * 60 * 24
RESET_TOKEN_MAX_AGE = 60 * 60


RequestLike = HttpRequest | APIRequest


def _request_metadata(request: RequestLike) -> dict[str, Any]:
    return {
        "ip_address": request.META.get("REMOTE_ADDR"),
        "user_agent": request.META.get("HTTP_USER_AGENT", "")[:500],
    }


def audit_auth_event(
    request: RequestLike,
    action: str,
    user: User | None = None,
) -> None:
    """Record an auth event without storing email, tokens, or credentials."""
    AuditLog.objects.create(
        actor=user,
        action=f"auth.{action}",
        target_type="user" if user else "",
        target_id=str(user.pk) if user else "",
        **_request_metadata(request),
    )


def _send_signed_email(user: User, purpose: str) -> None:
    """Build and send a verification or password-reset link."""
    if purpose == "email-verification":
        token = signing.dumps(
            {"user_id": str(user.pk)},
            salt=EMAIL_TOKEN_SALT,
        )
        path = "/verify-email"
        subject = "Verify your Car Sales account"
        message = "Use this link to verify your email address."
    else:
        token = signing.dumps(
            {
                "user_id": str(user.pk),
                "token": default_token_generator.make_token(user),
            },
            salt=RESET_TOKEN_SALT,
        )
        path = "/reset-password"
        subject = "Reset your Car Sales password"
        message = "Use this link to reset your password."

    link = f"{settings.FRONTEND_URL.rstrip('/')}{path}?token={token}"
    send_mail(
        subject,
        f"{message}\n\n{link}",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )


@transaction.atomic
def register_user(
    *,
    email: str,
    full_name: str,
    phone: str,
    password: str,
    request: RequestLike,
) -> User:
    """Create a customer, profile, and email-verification message atomically."""
    email = email.strip().lower()
    if User.objects.filter(email__iexact=email).exists():
        raise APIValidationError(
            {"email": "An account with this email already exists."}
        )

    user = User.objects.create_user(
        email=email,
        full_name=full_name.strip(),
        phone=phone,
        role=User.Role.CUSTOMER,
        auth_provider=User.AuthProvider.EMAIL,
        is_verified=False,
    )
    user.set_password(password)
    user.save(update_fields=("password", "is_staff"))
    _send_signed_email(user, "email-verification")
    audit_auth_event(request, "register", user)
    return user


def verify_email(token: str) -> User:
    """Validate a time-limited signed token and mark its account verified."""
    try:
        payload = signing.loads(
            token,
            salt=EMAIL_TOKEN_SALT,
            max_age=EMAIL_TOKEN_MAX_AGE,
        )
    except (signing.BadSignature, signing.SignatureExpired) as exc:
        raise APIValidationError(
            {"token": "Verification link is invalid or expired."}
        ) from exc

    try:
        user = User.objects.get(pk=payload["user_id"], is_active=True)
    except (User.DoesNotExist, KeyError, TypeError, ValueError) as exc:
        raise APIValidationError(
            {"token": "Verification link is invalid or expired."}
        ) from exc

    if not user.is_verified:
        user.is_verified = True
        user.save(update_fields=("is_verified",))
    return user


def send_password_reset(email: str) -> None:
    """Send a reset link only for an active account without exposing existence."""
    user = User.objects.filter(email__iexact=email.strip(), is_active=True).first()
    if user:
        _send_signed_email(user, "password-reset")


def resend_verification_email(user: User, request: RequestLike) -> None:
    """Resend an email-verification message to the authenticated account."""
    if user.is_active and not user.is_verified:
        _send_signed_email(user, "email-verification")
        audit_auth_event(request, "verification_resent", user)


def reset_password(*, token: str, new_password: str) -> User:
    """Validate a signed reset token, then replace the account password."""
    try:
        payload = signing.loads(
            token,
            salt=RESET_TOKEN_SALT,
            max_age=RESET_TOKEN_MAX_AGE,
        )
        user = User.objects.get(pk=payload["user_id"], is_active=True)
        reset_token = payload["token"]
    except (signing.BadSignature, signing.SignatureExpired) as exc:
        raise APIValidationError(
            {"token": "Password reset link is invalid or expired."}
        ) from exc
    except (User.DoesNotExist, KeyError, TypeError, ValueError) as exc:
        raise APIValidationError(
            {"token": "Password reset link is invalid or expired."}
        ) from exc

    if not default_token_generator.check_token(user, reset_token):
        raise APIValidationError(
            {"token": "Password reset link is invalid or expired."}
        )
    try:
        password_validation.validate_password(new_password, user)
    except ValidationError as exc:
        raise APIValidationError({"new_password": exc.messages}) from exc
    user.set_password(new_password)
    user.save(update_fields=("password",))
    return user


def authenticate_user(
    *,
    email: str,
    password: str,
    request: RequestLike,
) -> User:
    """Authenticate by normalized email and record successful or failed attempts."""
    user = authenticate(
        request,
        username=email.strip().lower(),
        password=password,
    )
    if user is None:
        audit_auth_event(request, "login_failed")
        raise AuthenticationFailed("Invalid email or password.")
    audit_auth_event(request, "login", user)
    return user


def authenticate_google_user(*, credential: str, request: RequestLike) -> User:
    """Verify a Google ID token, safely link/create the corresponding customer."""
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "")
    if not client_id:
        raise APIValidationError({"detail": "Google sign-in is not configured."})

    try:
        claims = id_token.verify_oauth2_token(
            credential,
            GoogleRequest(),
            audience=client_id,
        )
    except (ValueError, GoogleAuthError) as exc:
        audit_auth_event(request, "google_login_failed")
        raise AuthenticationFailed("Google sign-in could not be verified.") from exc

    issuer = claims.get("iss")
    email = claims.get("email", "").strip().lower()
    google_sub = claims.get("sub")
    if (
        issuer not in {"accounts.google.com", "https://accounts.google.com"}
        or claims.get("email_verified") is not True
        or not email
        or not google_sub
    ):
        audit_auth_event(request, "google_login_failed")
        raise AuthenticationFailed("Google sign-in could not be verified.")

    user = User.objects.filter(google_sub=google_sub).first()
    if user is None:
        user = User.objects.filter(email__iexact=email).first()
        if user:
            if user.google_sub and user.google_sub != google_sub:
                raise AuthenticationFailed("Google sign-in could not be verified.")
            user.google_sub = google_sub
            user.auth_provider = User.AuthProvider.GOOGLE
            user.is_verified = True
            user.save(update_fields=("google_sub", "auth_provider", "is_verified"))
        else:
            user = User.objects.create_user(
                email=email,
                full_name=claims.get("name", email.partition("@")[0])[:150],
                role=User.Role.CUSTOMER,
                auth_provider=User.AuthProvider.GOOGLE,
                google_sub=google_sub,
                is_verified=True,
                is_active=True,
            )
            picture = claims.get("picture", "")
            if picture:
                user.profile.avatar_url = picture
                user.profile.save(update_fields=("avatar_url",))

    if not user.is_active:
        audit_auth_event(request, "google_login_failed")
        raise AuthenticationFailed("Invalid email or password.")
    audit_auth_event(request, "google_login", user)
    return user


def update_profile(user: User, values: dict[str, Any]) -> User:
    """Persist editable account and profile fields from the validated payload."""
    profile_values = values.pop("profile", {})
    for field, value in values.items():
        setattr(user, field, value)
    if values:
        user.save(update_fields=tuple(values))

    profile = user.profile
    for field, value in profile_values.items():
        setattr(profile, field, value)
    if profile_values:
        profile.save(update_fields=tuple(profile_values))
    return user


def change_password(
    *,
    user: User,
    new_password: str,
    request: RequestLike,
) -> None:
    """Save a validated password change and record the security event."""
    user.set_password(new_password)
    user.save(update_fields=("password",))
    audit_auth_event(request, "password_changed", user)


@transaction.atomic
def update_managed_user(
    user_id,
    values: dict[str, Any],
    *,
    actor: User,
    request: RequestLike,
) -> User:
    """Apply admin-managed role and active-state changes with an audit record."""
    try:
        user = User.objects.select_for_update().get(pk=user_id)
    except User.DoesNotExist as exc:
        raise NotFound("User not found.") from exc

    changes = {}
    for field, value in values.items():
        old_value = getattr(user, field)
        if old_value != value:
            changes[field] = {"from": old_value, "to": value}
            setattr(user, field, value)

    if changes:
        update_fields = set(changes)
        if "role" in changes:
            update_fields.add("is_staff")
        user.save(update_fields=tuple(sorted(update_fields)))
        AuditLog.objects.create(
            actor=actor,
            action="user.admin_updated",
            target_type="user",
            target_id=str(user.pk),
            metadata={"changes": changes},
            **_request_metadata(request),
        )
    return user
