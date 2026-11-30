import logging

from django.conf import settings
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import update_last_login
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.pagination import StandardPagination

from . import selectors, services
from .authentication import enforce_request_csrf
from .models import User
from .permissions import IsAdmin
from .serializers import (
    AdminUserListFilterSerializer,
    AdminUserSerializer,
    AdminUserUpdateSerializer,
    ChangePasswordSerializer,
    GoogleLoginSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserMeSerializer,
    VerifyEmailSerializer,
)
from .throttles import AuthRateThrottle

logger = logging.getLogger(__name__)


def _set_auth_cookies(
    response: Response,
    access: str,
    refresh: str | None = None,
) -> None:
    response.set_cookie(
        settings.ACCESS_TOKEN_COOKIE,
        access,
        max_age=int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()),
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )
    if refresh is not None:
        response.set_cookie(
            settings.REFRESH_TOKEN_COOKIE,
            refresh,
            max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite=settings.COOKIE_SAMESITE,
            path="/",
        )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(
        settings.ACCESS_TOKEN_COOKIE,
        path="/",
        samesite=settings.COOKIE_SAMESITE,
    )
    response.delete_cookie(
        settings.REFRESH_TOKEN_COOKIE,
        path="/",
        samesite=settings.COOKIE_SAMESITE,
    )


def _token_response(user: User) -> Response:
    update_last_login(None, user)
    refresh = RefreshToken.for_user(user)
    response = Response(UserMeSerializer(user).data)
    _set_auth_cookies(response, str(refresh.access_token), str(refresh))
    return response


class PublicAuthView(APIView):
    authentication_classes = ()

    def get_authenticate_header(self, request: Request) -> str:
        return "Bearer"


@extend_schema(
    responses={
        200: OpenApiResponse(description="CSRF cookie is available to the client")
    }
)
@method_decorator(ensure_csrf_cookie, name="dispatch")
class CSRFCookieView(PublicAuthView):
    permission_classes = (AllowAny,)

    def get(self, request: Request) -> Response:
        return Response({"csrf_token": get_token(request)})


@extend_schema(
    request=RegisterSerializer,
    responses={
        201: UserMeSerializer,
        400: OpenApiResponse(description="Invalid registration"),
    },
)
class RegisterView(PublicAuthView):
    permission_classes = (AllowAny,)
    throttle_classes = (AuthRateThrottle,)

    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserMeSerializer(user).data, status=status.HTTP_201_CREATED)


@extend_schema(
    request=LoginSerializer,
    responses={
        200: UserMeSerializer,
        401: OpenApiResponse(description="Invalid credentials"),
    },
)
class LoginView(PublicAuthView):
    permission_classes = (AllowAny,)
    throttle_classes = (AuthRateThrottle,)

    def post(self, request: Request) -> Response:
        enforce_request_csrf(request._request)
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.authenticate_user(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            request=request,
        )
        return _token_response(user)


@extend_schema(
    request=GoogleLoginSerializer,
    responses={
        200: UserMeSerializer,
        401: OpenApiResponse(description="Google token rejected"),
    },
)
class GoogleLoginView(PublicAuthView):
    permission_classes = (AllowAny,)
    throttle_classes = (AuthRateThrottle,)

    def post(self, request: Request) -> Response:
        enforce_request_csrf(request._request)
        serializer = GoogleLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.authenticate_google_user(
            credential=serializer.validated_data["id_token"],
            request=request,
        )
        return _token_response(user)


@extend_schema(
    request=None,
    responses={200: OpenApiResponse(description="Access and refresh cookies rotated")},
)
class RefreshView(PublicAuthView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"

    def post(self, request: Request) -> Response:
        raw_refresh = request.COOKIES.get(settings.REFRESH_TOKEN_COOKIE)
        if not raw_refresh:
            raise AuthenticationFailed("Refresh token is missing.")
        enforce_request_csrf(request._request)
        serializer = TokenRefreshSerializer(data={"refresh": raw_refresh})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as exc:
            raise AuthenticationFailed("Refresh token is invalid or expired.") from exc
        response = Response({"detail": "Tokens refreshed."})
        _set_auth_cookies(
            response,
            serializer.validated_data["access"],
            serializer.validated_data.get("refresh"),
        )
        return response


@extend_schema(
    request=None,
    responses={
        205: OpenApiResponse(description="Refresh token revoked and cookies cleared")
    },
)
class LogoutView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        raw_refresh = request.COOKIES.get(settings.REFRESH_TOKEN_COOKIE)
        if raw_refresh:
            try:
                RefreshToken(raw_refresh).blacklist()
            except TokenError:
                logger.info("Logout received an expired or invalid refresh token.")
        services.audit_auth_event(request, "logout", request.user)
        response = Response(status=status.HTTP_205_RESET_CONTENT)
        _clear_auth_cookies(response)
        return response


@extend_schema(
    request=VerifyEmailSerializer,
    responses={200: OpenApiResponse(description="Email address verified")},
)
class VerifyEmailView(PublicAuthView):
    permission_classes = (AllowAny,)
    throttle_classes = (AuthRateThrottle,)

    def post(self, request: Request) -> Response:
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.verify_email(serializer.validated_data["token"])
        services.audit_auth_event(request, "email_verified", user)
        return Response({"detail": "Email address verified."})


@extend_schema(
    request=None,
    responses={
        200: OpenApiResponse(description="Verification email request processed")
    },
)
class ResendVerificationView(APIView):
    permission_classes = (IsAuthenticated,)
    throttle_classes = (AuthRateThrottle,)

    def post(self, request: Request) -> Response:
        services.resend_verification_email(request.user, request)
        return Response(
            {"detail": "If verification is needed, an email has been sent."}
        )


@extend_schema(
    request=PasswordResetRequestSerializer,
    responses={
        200: OpenApiResponse(
            description="If the account exists, a reset email was sent"
        )
    },
)
class PasswordResetRequestView(PublicAuthView):
    permission_classes = (AllowAny,)
    throttle_classes = (AuthRateThrottle,)

    def post(self, request: Request) -> Response:
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.send_password_reset(serializer.validated_data["email"])
        return Response(
            {"detail": "If the account exists, a password reset email was sent."}
        )


@extend_schema(
    request=PasswordResetConfirmSerializer,
    responses={200: OpenApiResponse(description="Password has been reset")},
)
class PasswordResetConfirmView(PublicAuthView):
    permission_classes = (AllowAny,)
    throttle_classes = (AuthRateThrottle,)

    def post(self, request: Request) -> Response:
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.reset_password(**serializer.validated_data)
        services.audit_auth_event(request, "password_reset", user)
        return Response({"detail": "Password has been reset."})


@extend_schema(
    responses={200: UserMeSerializer},
    request=UserMeSerializer,
)
class UserMeView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        return Response(UserMeSerializer(request.user).data)

    def patch(self, request: Request) -> Response:
        request_data = request.data
        flattened_profile_fields = {
            key.removeprefix("profile."): request_data[key]
            for key in (
                "profile.avatar",
                "profile.address",
                "profile.city",
                "profile.bio",
            )
            if key in request_data
        }
        if flattened_profile_fields:
            request_data = {
                key: request_data[key]
                for key in request_data
                if not key.startswith("profile.")
            }
            request_data["profile"] = flattened_profile_fields
        serializer = UserMeSerializer(
            request.user,
            data=request_data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


@extend_schema(
    request=ChangePasswordSerializer,
    responses={200: OpenApiResponse(description="Password has been changed")},
)
class ChangePasswordView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        services.change_password(
            user=request.user,
            new_password=serializer.validated_data["new_password"],
            request=request,
        )
        update_session_auth_hash(request, request.user)
        return Response({"detail": "Password has been changed."})


class AdminUserListView(APIView):
    permission_classes = (IsAdmin,)
    pagination_class = StandardPagination

    @extend_schema(
        tags=["Admin"],
        summary="List users for administration",
        parameters=[AdminUserListFilterSerializer],
        responses=AdminUserSerializer(many=True),
    )
    def get(self, request: Request) -> Response:
        filters = AdminUserListFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        queryset = selectors.admin_user_queryset(
            search=filters.validated_data.get("search", "").strip()
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = AdminUserSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminUserDetailView(APIView):
    permission_classes = (IsAdmin,)

    @extend_schema(
        tags=["Admin"],
        summary="Update a user's role or active state",
        request=AdminUserUpdateSerializer,
        responses=AdminUserSerializer,
    )
    def patch(self, request: Request, user_id) -> Response:
        serializer = AdminUserUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.update_managed_user(
            user_id,
            serializer.validated_data,
            actor=request.user,
            request=request,
        )
        return Response(AdminUserSerializer(user).data)
