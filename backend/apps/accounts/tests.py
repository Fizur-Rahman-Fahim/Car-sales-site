import re
from io import BytesIO
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient, APITestCase

from apps.core.models import AuditLog

from .models import Profile, User
from .permissions import IsAdmin, IsCustomer, IsOwnerOrStaff, IsStaffOrAdmin
from .serializers import ProfileSerializer


class UserModelTests(TestCase):
    def test_user_email_is_normalized_and_profile_is_created(self):
        user = User.objects.create_user(
            email="  CUSTOMER@Example.COM ",
            password="CorrectHorseBattery9!",
            full_name="Test Customer",
        )

        self.assertEqual(user.email, "customer@example.com")
        self.assertTrue(Profile.objects.filter(user=user).exists())
        self.assertFalse(user.is_staff)

    def test_staff_role_sets_django_staff_flag(self):
        user = User.objects.create_user(
            email="staff@example.com",
            password="CorrectHorseBattery9!",
            full_name="Staff Member",
            role=User.Role.STAFF,
        )

        self.assertTrue(user.is_staff)


class AccountApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        csrf_response = self.client.get("/api/v1/auth/csrf")
        self.csrf = csrf_response.json()["csrf_token"]
        self.user = User.objects.create_user(
            email="customer@example.com",
            password="CorrectHorseBattery9!",
            full_name="Test Customer",
            is_verified=True,
        )

    def login(self):
        response = self.client.post(
            "/api/v1/auth/login",
            {"email": self.user.email, "password": "CorrectHorseBattery9!"},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )
        self.assertEqual(response.status_code, 200)
        return response

    def csrf_token(self):
        response = self.client.get("/api/v1/auth/csrf")
        self.assertEqual(response.status_code, 200)
        return response.json()["csrf_token"]

    def test_login_sets_http_only_access_and_refresh_cookies(self):
        response = self.login()

        self.assertTrue(response.cookies["access_token"]["httponly"])
        self.assertTrue(response.cookies["refresh_token"]["httponly"])
        self.assertTrue(response.cookies["access_token"]["secure"])
        self.assertEqual(response.cookies["access_token"]["samesite"], "Lax")
        self.assertNotIn("google_sub", response.json())
        self.assertNotIn("password", response.json())
        self.assertTrue(
            AuditLog.objects.filter(actor=self.user, action="auth.login").exists()
        )

    def test_login_returns_same_generic_error_for_bad_password(self):
        response = self.client.post(
            "/api/v1/auth/login",
            {"email": self.user.email, "password": "incorrect"},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json()["error"]["message"],
            "Invalid email or password.",
        )
        self.assertTrue(AuditLog.objects.filter(action="auth.login_failed").exists())

    def test_login_rejects_missing_csrf_header(self):
        response = self.client.post(
            "/api/v1/auth/login",
            {"email": self.user.email, "password": "CorrectHorseBattery9!"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_cookie_authenticated_unsafe_request_requires_csrf(self):
        self.login()
        response = self.client.patch(
            "/api/v1/users/me",
            {"full_name": "Updated Name"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

        csrf_token = self.csrf_token()
        response = self.client.patch(
            "/api/v1/users/me",
            {"full_name": "Updated Name"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["full_name"], "Updated Name")

    def test_multipart_profile_fields_are_saved_as_nested_data(self):
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            "/api/v1/users/me",
            {
                "full_name": "Updated Name",
                "profile.address": "12 Example Road",
                "profile.city": "Dhaka",
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["profile"]["address"], "12 Example Road")
        self.assertEqual(response.json()["profile"]["city"], "Dhaka")

    def test_refresh_rotates_and_blacklists_old_refresh_cookie(self):
        login = self.login()
        original_refresh = login.cookies["refresh_token"].value
        csrf_token = self.csrf_token()

        response = self.client.post(
            "/api/v1/auth/refresh",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 200)
        new_refresh = response.cookies["refresh_token"].value
        self.assertNotEqual(original_refresh, new_refresh)

        self.client.cookies["refresh_token"] = original_refresh
        replay = self.client.post(
            "/api/v1/auth/refresh",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(replay.status_code, 401)

    def test_register_sends_verification_link_and_token_verifies_account(self):
        response = self.client.post(
            "/api/v1/auth/register",
            {
                "email": "new@example.com",
                "full_name": "New Customer",
                "phone": "01712345678",
                "password": "CorrectHorseBattery9!",
            },
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )

        self.assertEqual(response.status_code, 201)
        new_user = User.objects.get(email="new@example.com")
        self.assertFalse(new_user.is_verified)
        self.assertTrue(Profile.objects.filter(user=new_user).exists())
        self.assertEqual(len(mail.outbox), 1)
        token = re.search(r"\?token=([^\s]+)", mail.outbox[0].body).group(1)

        verify = self.client.post(
            "/api/v1/auth/verify-email",
            {"token": token},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )
        self.assertEqual(verify.status_code, 200)
        new_user.refresh_from_db()
        self.assertTrue(new_user.is_verified)

    def test_authenticated_user_can_resend_verification_email(self):
        self.user.is_verified = False
        self.user.save(update_fields=("is_verified",))
        self.login()

        response = self.client.post(
            "/api/v1/auth/resend-verification",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(
            AuditLog.objects.filter(
                actor=self.user,
                action="auth.verification_resent",
            ).exists()
        )

    def test_password_reset_response_does_not_disclose_unknown_email(self):
        unknown_response = self.client.post(
            "/api/v1/auth/password-reset",
            {"email": "unknown@example.com"},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )
        known_response = self.client.post(
            "/api/v1/auth/password-reset",
            {"email": self.user.email},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )

        self.assertEqual(unknown_response.status_code, 200)
        self.assertEqual(unknown_response.json(), known_response.json())
        self.assertEqual(len(mail.outbox), 1)
        token = re.search(r"\?token=([^\s]+)", mail.outbox[0].body).group(1)

        reset = self.client.post(
            "/api/v1/auth/password-reset/confirm",
            {"token": token, "new_password": "NewSecurePassword2026!"},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )
        self.assertEqual(reset.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewSecurePassword2026!"))
        self.assertTrue(
            AuditLog.objects.filter(
                actor=self.user,
                action="auth.password_reset",
            ).exists()
        )

    def test_logout_revokes_refresh_and_clears_cookies(self):
        login = self.login()
        refresh_token = login.cookies["refresh_token"].value
        csrf_token = self.csrf_token()

        response = self.client.post(
            "/api/v1/auth/logout",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 205)
        self.assertEqual(response.cookies["access_token"].value, "")
        self.assertEqual(response.cookies["refresh_token"].value, "")
        self.client.cookies["refresh_token"] = refresh_token
        replay = self.client.post(
            "/api/v1/auth/refresh",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(replay.status_code, 401)

    def test_change_password_requires_current_password_and_replaces_it(self):
        self.login()
        response = self.client.post(
            "/api/v1/users/me/change-password",
            {
                "current_password": "CorrectHorseBattery9!",
                "new_password": "AnotherSecurePassword2026!",
            },
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("AnotherSecurePassword2026!"))
        self.assertTrue(
            AuditLog.objects.filter(
                actor=self.user,
                action="auth.password_changed",
            ).exists()
        )

    def test_me_does_not_allow_role_escalation(self):
        self.login()
        csrf_token = self.csrf_token()

        response = self.client.patch(
            "/api/v1/users/me",
            {"role": "admin", "is_staff": True},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.CUSTOMER)
        self.assertFalse(self.user.is_staff)

    def test_api_schema_documents_auth_routes_and_cookie_auth(self):
        response = self.client.get(
            "/api/schema/",
            HTTP_ACCEPT="application/json",
        )

        self.assertEqual(response.status_code, 200)
        schema = response.json()
        self.assertIn("/api/v1/auth/google", schema["paths"])
        self.assertIn(
            "cookieJWTAuth",
            schema["components"]["securitySchemes"],
        )

    @override_settings(GOOGLE_CLIENT_ID="google-client-id")
    @patch("apps.accounts.services.id_token.verify_oauth2_token")
    def test_google_login_links_verified_email_without_changing_role(self, verify):
        self.user.is_verified = False
        self.user.save(update_fields=("is_verified",))
        verify.return_value = {
            "iss": "https://accounts.google.com",
            "email": self.user.email,
            "email_verified": True,
            "sub": "google-user-id",
            "name": "Google Customer",
        }

        response = self.client.post(
            "/api/v1/auth/google",
            {"id_token": "signed-google-token"},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.google_sub, "google-user-id")
        self.assertEqual(self.user.role, User.Role.CUSTOMER)
        self.assertTrue(self.user.is_verified)

    @override_settings(GOOGLE_CLIENT_ID="google-client-id")
    @patch("apps.accounts.services.id_token.verify_oauth2_token")
    def test_google_login_rejects_unverified_email(self, verify):
        verify.return_value = {
            "iss": "accounts.google.com",
            "email": "attacker@example.com",
            "email_verified": False,
            "sub": "attacker-id",
        }

        missing_csrf = self.client.post(
            "/api/v1/auth/google",
            {"id_token": "signed-google-token"},
            format="json",
        )
        self.assertEqual(missing_csrf.status_code, 403)
        verify.assert_not_called()

        response = self.client.post(
            "/api/v1/auth/google",
            {"id_token": "signed-google-token"},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )
        self.assertEqual(response.status_code, 401)

    @override_settings(GOOGLE_CLIENT_ID="google-client-id")
    @patch("apps.accounts.services.id_token.verify_oauth2_token")
    def test_google_login_creates_customer_with_unusable_password(self, verify):
        verify.return_value = {
            "iss": "accounts.google.com",
            "email": "google@example.com",
            "email_verified": True,
            "sub": "new-google-id",
            "name": "Google Customer",
            "picture": "https://example.com/avatar.png",
        }

        response = self.client.post(
            "/api/v1/auth/google",
            {"id_token": "signed-google-token"},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf,
        )

        self.assertEqual(response.status_code, 200)
        user = User.objects.get(email="google@example.com")
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertTrue(user.is_verified)
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.profile.avatar_url, "https://example.com/avatar.png")


class AccountPermissionTests(TestCase):
    def test_role_permissions_and_ownership(self):
        customer = User.objects.create_user(
            email="customer@example.com",
            password="CorrectHorseBattery9!",
            full_name="Customer",
        )
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password="CorrectHorseBattery9!",
        )
        other = User.objects.create_user(
            email="other@example.com",
            password="CorrectHorseBattery9!",
            full_name="Other",
        )
        obj = type("OwnedObject", (), {"user_id": customer.pk})()
        customer_request = type("Request", (), {"user": customer})()
        admin_request = type("Request", (), {"user": admin})()

        self.assertTrue(IsCustomer().has_permission(customer_request, None))
        self.assertTrue(IsAdmin().has_permission(admin_request, None))
        self.assertTrue(IsStaffOrAdmin().has_permission(admin_request, None))
        self.assertTrue(
            IsOwnerOrStaff().has_object_permission(customer_request, None, obj)
        )
        self.assertFalse(
            IsOwnerOrStaff().has_object_permission(
                type("Request", (), {"user": other})(),
                None,
                obj,
            )
        )
        self.assertTrue(
            IsOwnerOrStaff().has_object_permission(admin_request, None, obj)
        )


class ProfileImageValidationTests(TestCase):
    def test_valid_avatar_gets_a_randomized_filename(self):
        image_bytes = BytesIO()
        Image.new("RGB", (4, 4), color="blue").save(image_bytes, format="PNG")
        upload = SimpleUploadedFile(
            "user-provided-name.png",
            image_bytes.getvalue(),
            content_type="image/png",
        )
        serializer = ProfileSerializer(data={"avatar": upload})

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertRegex(
            serializer.validated_data["avatar"].name,
            r"^[0-9a-f]{32}\.png$",
        )

    def test_rejects_non_image_avatar(self):
        upload = SimpleUploadedFile(
            "avatar.svg",
            b"<svg></svg>",
            content_type="image/svg+xml",
        )
        serializer = ProfileSerializer(data={"avatar": upload})

        self.assertFalse(serializer.is_valid())
        self.assertIn("avatar", serializer.errors)


class AdminUserManagementApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="user-admin@example.com",
            password="CorrectHorseBattery9!",
            full_name="User Admin",
            role=User.Role.ADMIN,
        )
        self.staff = User.objects.create_user(
            email="managed-staff@example.com",
            password="CorrectHorseBattery9!",
            full_name="Managed Staff",
            role=User.Role.STAFF,
        )
        self.customer = User.objects.create_user(
            email="managed-customer@example.com",
            password="CorrectHorseBattery9!",
            full_name="Managed Customer",
        )

    def test_only_admin_can_list_and_update_users(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get("/api/v1/admin/users/").status_code, 403)

        self.client.force_authenticate(self.admin)
        listed = self.client.get("/api/v1/admin/users/")
        self.assertEqual(listed.status_code, 200)
        customer_data = next(
            item
            for item in listed.data["results"]
            if item["id"] == str(self.customer.pk)
        )
        self.assertEqual(
            set(customer_data),
            {
                "id",
                "email",
                "full_name",
                "role",
                "is_active",
                "is_verified",
                "date_joined",
            },
        )
        self.assertNotIn("phone", customer_data)

        response = self.client.patch(
            f"/api/v1/admin/users/{self.customer.pk}/",
            {"role": "staff", "is_active": False},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.role, User.Role.STAFF)
        self.assertFalse(self.customer.is_active)
        self.assertTrue(self.customer.is_staff)
        log = AuditLog.objects.get(
            actor=self.admin,
            action="user.admin_updated",
            target_id=str(self.customer.pk),
        )
        self.assertEqual(
            log.metadata["changes"]["role"],
            {"from": "customer", "to": "staff"},
        )

    def test_update_rejects_fields_outside_admin_contract(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            f"/api/v1/admin/users/{self.customer.pk}/",
            {"is_superuser": True},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_superuser)

    def test_user_search_is_validated_and_paginated(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(
            "/api/v1/admin/users/",
            {"search": "Managed Customer", "page_size": 1},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(len(response.data["results"]), 1)

        invalid = self.client.get("/api/v1/admin/users/", {"unexpected": "value"})
        self.assertEqual(invalid.status_code, 400)

    def test_rejects_avatar_larger_than_three_megabytes(self):
        upload = SimpleUploadedFile(
            "avatar.png",
            b"x" * (3 * 1024 * 1024 + 1),
            content_type="image/png",
        )
        serializer = ProfileSerializer(data={"avatar": upload})

        self.assertFalse(serializer.is_valid())
        self.assertIn("avatar", serializer.errors)
