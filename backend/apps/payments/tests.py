from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.bookings.services import create_booking
from apps.cars.models import Brand, Car, Category
from apps.core.exceptions import DomainConflict
from apps.core.models import AuditLog

from . import services
from .client import GatewayUnavailable, SSLCommerzClient
from .models import Payment

VALIDATION_RESPONSE = {
    "status": "VALID",
    "tran_id": "",
    "val_id": "VAL-123",
    "amount": "367500.00",
    "currency": "BDT",
    "store_amount": "366000.00",
    "bank_tran_id": "BANK-123",
    "card_type": "BKASH-Bkash",
}


class PaymentSetupMixin:
    def setUp(self):
        super().setUp()
        self.brand = Brand.objects.create(name="Honda")
        self.category = Category.objects.create(name="Sedan")
        self.car = Car.objects.create(
            brand=self.brand,
            category=self.category,
            title="Honda Civic 2022",
            model_year=2022,
            price=Decimal("2450000.00"),
            fuel_type=Car.FuelType.PETROL,
            transmission=Car.Transmission.AUTOMATIC,
            mileage_km=25000,
            engine_cc=1500,
            color="Black",
            condition=Car.Condition.USED,
            description="A well-maintained sedan.",
        )
        self.customer = User.objects.create_user(
            email="pay@example.com",
            password="CorrectHorseBattery9!",
            full_name="Payment Customer",
            phone="01712345678",
            is_verified=True,
        )
        self.other_customer = User.objects.create_user(
            email="pay-other@example.com",
            password="CorrectHorseBattery9!",
            full_name="Other Payment Customer",
            is_verified=True,
        )
        self.admin = User.objects.create_user(
            email="pay-admin@example.com",
            password="CorrectHorseBattery9!",
            full_name="Payment Admin",
            role=User.Role.ADMIN,
        )
        self.booking = create_booking(self.customer, self.car.pk)

    def create_payment(self, *, booking=None, status=Payment.Status.INITIATED):
        booking = booking or self.booking
        return Payment.objects.create(
            booking=booking,
            tran_id=f"PAY-{Payment.objects.count():024d}",
            amount=booking.booking_amount,
            status=status,
        )

    def valid_response(self, payment, **overrides):
        data = {**VALIDATION_RESPONSE, "tran_id": payment.tran_id}
        data.update(overrides)
        return data


@override_settings(
    SSLCOMMERZ_STORE_ID="store-id",
    SSLCOMMERZ_STORE_PASSWORD="store-password",
    SSLCOMMERZ_IS_SANDBOX=True,
    BACKEND_URL="http://localhost:8000",
)
class PaymentServiceTests(PaymentSetupMixin, TestCase):
    @patch(
        "apps.payments.services.SSLCommerzClient.initiate_session",
        return_value="https://sandbox.sslcommerz.com/gwprocess/checkout",
    )
    def test_initiation_uses_server_calculated_amount_and_secure_callback_urls(
        self,
        initiate_session,
    ):
        payment, gateway_url = services.initiate_payment(
            self.customer,
            self.booking.pk,
        )

        self.assertEqual(payment.amount, self.booking.booking_amount)
        self.assertEqual(
            gateway_url, "https://sandbox.sslcommerz.com/gwprocess/checkout"
        )
        payload = initiate_session.call_args.args[0]
        self.assertEqual(payload["total_amount"], "367500.00")
        self.assertEqual(payload["store_passwd"], "store-password")
        self.assertEqual(payload["currency"], "BDT")
        self.assertTrue(payload["success_url"].endswith("/payments/success/"))
        self.assertEqual(
            AuditLog.objects.filter(action="payment.initiated").count(),
            1,
        )

    @patch("apps.payments.services.SSLCommerzClient.initiate_session")
    def test_missing_phone_prevents_payment_attempt(self, initiate_session):
        self.customer.phone = ""
        self.customer.save(update_fields=("phone",))

        with self.assertRaisesMessage(ValidationError, "phone"):
            services.initiate_payment(self.customer, self.booking.pk)

        self.assertFalse(Payment.objects.exists())
        initiate_session.assert_not_called()

    @patch(
        "apps.payments.services.SSLCommerzClient.validate_payment",
        autospec=True,
    )
    @patch("apps.payments.services._enqueue_booking_confirmation")
    def test_validated_callback_confirms_booking_and_is_idempotent(
        self,
        enqueue_confirmation,
        validate_payment,
    ):
        payment = self.create_payment()
        validate_payment.return_value = self.valid_response(payment)

        with self.captureOnCommitCallbacks(execute=True):
            first = services.process_gateway_result(
                tran_id=payment.tran_id,
                val_id="VAL-123",
                raw_response={"status": "VALID", "card_no": "sensitive"},
            )
        second = services.process_gateway_result(
            tran_id=payment.tran_id,
            val_id="VAL-123",
            raw_response={"status": "VALID"},
        )

        self.booking.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(first.status, Payment.Status.PAID)
        self.assertEqual(second.status, Payment.Status.PAID)
        self.assertEqual(self.booking.status, Booking.Status.CONFIRMED)
        self.assertEqual(payment.gateway_fee, Decimal("1500.00"))
        self.assertNotIn("card_no", payment.raw_response["callback"])
        self.assertEqual(enqueue_confirmation.call_count, 1)
        self.assertEqual(validate_payment.call_count, 1)

    @patch("apps.payments.services.SSLCommerzClient.validate_payment")
    def test_amount_tampering_is_rejected_and_booking_remains_pending(
        self,
        validate_payment,
    ):
        payment = self.create_payment()
        validate_payment.return_value = self.valid_response(
            payment,
            amount="1.00",
        )

        result = services.process_gateway_result(
            tran_id=payment.tran_id,
            val_id="VAL-123",
            raw_response={"status": "VALID"},
        )

        self.booking.refresh_from_db()
        self.assertEqual(result.status, Payment.Status.FAILED)
        self.assertEqual(self.booking.status, Booking.Status.PENDING_PAYMENT)

    @patch("apps.payments.services.SSLCommerzClient.validate_payment")
    def test_wrong_tran_id_or_currency_never_marks_payment_paid(self, validate_payment):
        payment = self.create_payment()
        validate_payment.return_value = self.valid_response(
            payment,
            tran_id="unrelated",
            currency="USD",
        )

        result = services.process_gateway_result(
            tran_id=payment.tran_id,
            val_id="VAL-123",
            raw_response={"status": "VALID"},
        )

        self.assertEqual(result.status, Payment.Status.FAILED)

    @patch("apps.payments.services.SSLCommerzClient.validate_payment")
    def test_second_valid_charge_is_available_for_admin_refund(self, validate_payment):
        first_payment = self.create_payment(status=Payment.Status.PAID)
        self.booking.status = Booking.Status.CONFIRMED
        self.booking.confirmed_at = timezone.now()
        self.booking.save(update_fields=("status", "confirmed_at", "updated_at"))
        second_payment = self.create_payment()
        validate_payment.return_value = self.valid_response(second_payment)

        result = services.process_gateway_result(
            tran_id=second_payment.tran_id,
            val_id="VAL-123",
            raw_response={"status": "VALID"},
        )

        first_payment.refresh_from_db()
        self.assertEqual(first_payment.status, Payment.Status.PAID)
        self.assertEqual(result.status, Payment.Status.REFUND_PENDING)
        self.assertEqual(result.refund_status, "duplicate_charge_review")
        self.assertEqual(result.refund_amount, second_payment.amount)
        self.assertEqual(result.bank_tran_id, "BANK-123")

    def test_failed_or_cancelled_callbacks_do_not_change_booking(self):
        payment = self.create_payment()

        services.mark_payment_failed(
            tran_id=payment.tran_id,
            status="cancelled",
            raw_response={"status": "CANCELLED"},
        )

        payment.refresh_from_db()
        self.booking.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.CANCELLED)
        self.assertEqual(self.booking.status, Booking.Status.PENDING_PAYMENT)

    @patch("apps.payments.services.SSLCommerzClient.initiate_refund")
    @patch("apps.payments.services.SSLCommerzClient.query_refund")
    @patch("apps.payments.services._enqueue_refund_notice")
    def test_admin_refund_queries_gateway_and_records_refund(
        self,
        enqueue_notice,
        query_refund,
        initiate_refund,
    ):
        payment = self.create_payment(status=Payment.Status.PAID)
        payment.bank_tran_id = "BANK-123"
        payment.paid_at = timezone.now()
        payment.save(update_fields=("bank_tran_id", "paid_at"))
        initiate_refund.return_value = {
            "status": "success",
            "refund_ref_id": "REF-123",
        }
        query_refund.return_value = {
            "status": "refunded",
            "refund_ref_id": "REF-123",
        }

        with self.captureOnCommitCallbacks(execute=True):
            result = services.refund_payment(
                payment.pk,
                amount=payment.amount,
                remarks="Customer cancellation",
                actor=self.admin,
            )

        self.assertEqual(result.status, Payment.Status.REFUNDED)
        self.assertEqual(result.refund_amount, payment.amount)
        self.assertEqual(result.refund_ref_id, "REF-123")
        initiate_refund.assert_called_once()
        query_refund.assert_called_once_with("REF-123")
        enqueue_notice.assert_called_once_with(str(payment.pk))

    def test_refund_amount_over_payment_is_rejected(self):
        payment = self.create_payment(status=Payment.Status.PAID)
        payment.bank_tran_id = "BANK-123"
        payment.save(update_fields=("bank_tran_id",))

        with self.assertRaisesMessage(ValidationError, "exceeds"):
            services.refund_payment(
                payment.pk,
                amount=payment.amount + Decimal("0.01"),
                remarks="Invalid amount",
                actor=self.admin,
            )

    def test_gateway_failure_blocks_unsafe_refund_retry_without_secrets(self):
        payment = self.create_payment(status=Payment.Status.PAID)
        payment.bank_tran_id = "BANK-123"
        payment.save(update_fields=("bank_tran_id",))

        with patch(
            "apps.payments.services.SSLCommerzClient.initiate_refund",
            side_effect=GatewayUnavailable(),
        ):
            with self.assertRaises(GatewayUnavailable):
                services.refund_payment(
                    payment.pk,
                    amount=payment.amount,
                    remarks="Retry later",
                    actor=self.admin,
                )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.REFUND_PENDING)
        self.assertEqual(payment.refund_status, "unknown")
        self.assertNotIn("store_passwd", str(payment.raw_response))
        with self.assertRaisesMessage(DomainConflict, "reconciled"):
            services.refund_payment(
                payment.pk,
                amount=payment.amount,
                remarks="Do not duplicate",
                actor=self.admin,
            )


class PaymentClientTests(TestCase):
    @override_settings(
        SSLCOMMERZ_IS_SANDBOX=True,
        SSLCOMMERZ_STORE_ID="safe-store",
        SSLCOMMERZ_STORE_PASSWORD="secret",
    )
    @patch("apps.payments.client.requests.request")
    def test_session_posts_form_data_and_returns_sslcommerz_url(self, request):
        request.return_value.json.return_value = {
            "status": "SUCCESS",
            "GatewayPageURL": "https://sandbox.sslcommerz.com/gwprocess/test",
        }

        url = SSLCommerzClient().initiate_session({"tran_id": "PAY-test"})

        self.assertEqual(url, "https://sandbox.sslcommerz.com/gwprocess/test")
        self.assertEqual(request.call_args.args[0], "POST")
        self.assertEqual(
            request.call_args.args[1],
            "https://sandbox.sslcommerz.com/gwprocess/v4/api.php",
        )
        self.assertEqual(request.call_args.kwargs["data"], {"tran_id": "PAY-test"})
        self.assertNotIn("secret", str(request.call_args))

    @patch("apps.payments.client.requests.request")
    def test_session_rejects_non_sslcommerz_redirect(self, request):
        request.return_value.json.return_value = {
            "status": "SUCCESS",
            "GatewayPageURL": "https://evilsslcommerz.com/collect",
        }

        with self.assertRaises(GatewayUnavailable):
            SSLCommerzClient().initiate_session({})

    @patch("apps.payments.client.requests.request")
    def test_network_failure_maps_to_safe_gateway_error(self, request):
        import requests

        request.side_effect = requests.Timeout("private connection detail")

        with self.assertRaises(GatewayUnavailable) as context:
            SSLCommerzClient().validate_payment("VAL-1")

        self.assertEqual(request.call_count, 3)
        self.assertNotIn("private connection detail", str(context.exception))

    @patch("apps.payments.client.requests.request")
    def test_validation_retries_transient_gateway_responses(self, request):
        unavailable = type("Response", (), {})()
        unavailable.status_code = 503
        available = type("Response", (), {})()
        available.status_code = 200
        available.json = lambda: {"status": "VALID"}
        available.raise_for_status = lambda: None
        request.side_effect = [unavailable, available]

        result = SSLCommerzClient().validate_payment("VAL-1")

        self.assertEqual(result, {"status": "VALID"})
        self.assertEqual(request.call_count, 2)


@override_settings(
    SSLCOMMERZ_STORE_ID="store-id",
    SSLCOMMERZ_STORE_PASSWORD="store-password",
    BACKEND_URL="http://localhost:8000",
)
class PaymentAPITests(PaymentSetupMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient(enforce_csrf_checks=True)

    @patch(
        "apps.payments.services.SSLCommerzClient.initiate_session",
        return_value="https://sandbox.sslcommerz.com/pay",
    )
    def test_payment_initiate_ignores_client_amount_and_uses_owned_booking(
        self,
        initiate_session,
    ):
        self.client.force_authenticate(self.customer)
        response = self.client.post(
            "/api/v1/payments/initiate/",
            {"booking_id": str(self.booking.pk), "amount": "1.00"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("gateway_url", response.json())
        self.assertNotIn("amount", response.json())
        payment = Payment.objects.get(pk=response.json()["payment_id"])
        self.assertEqual(payment.amount, self.booking.booking_amount)
        self.assertEqual(
            initiate_session.call_args.args[0]["total_amount"],
            f"{self.booking.booking_amount:.2f}",
        )

    @patch("apps.payments.services.SSLCommerzClient.initiate_session")
    def test_payment_initiate_does_not_disclose_foreign_booking(self, initiate_session):
        self.client.force_authenticate(self.other_customer)
        response = self.client.post(
            "/api/v1/payments/initiate/",
            {"booking_id": str(self.booking.pk)},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        initiate_session.assert_not_called()

    def test_callback_is_csrf_exempt_public_and_redirects(self):
        payment = Payment.objects.create(
            booking=self.booking,
            tran_id="PAY-CALLBACK",
            amount=self.booking.booking_amount,
        )

        response = self.client.post(
            "/api/v1/payments/fail/",
            {"tran_id": payment.tran_id},
            format="json",
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/payment/result?status=failed", response["Location"])
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.FAILED)

    @patch("apps.payments.services.SSLCommerzClient.validate_payment")
    def test_success_callback_redirects_only_after_gateway_validation(
        self,
        validate_payment,
    ):
        payment = Payment.objects.create(
            booking=self.booking,
            tran_id="PAY-SUCCESS",
            amount=self.booking.booking_amount,
        )
        validate_payment.return_value = {
            **VALIDATION_RESPONSE,
            "tran_id": payment.tran_id,
        }

        response = self.client.post(
            "/api/v1/payments/success/",
            {"tran_id": payment.tran_id, "val_id": "VAL-123"},
            format="json",
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/payment/result?status=success", response["Location"])
        validate_payment.assert_called_once_with("VAL-123")

    @patch("apps.payments.services.SSLCommerzClient.validate_payment")
    def test_ipn_validates_with_gateway_instead_of_trusting_post_status(
        self,
        validate_payment,
    ):
        payment = Payment.objects.create(
            booking=self.booking,
            tran_id="PAY-IPN",
            amount=self.booking.booking_amount,
        )
        validate_payment.return_value = {
            **VALIDATION_RESPONSE,
            "tran_id": payment.tran_id,
        }

        response = self.client.post(
            "/api/v1/payments/ipn/",
            {
                "tran_id": payment.tran_id,
                "val_id": "VAL-123",
                "status": "VALID",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PAID)
        validate_payment.assert_called_once_with("VAL-123")

    def test_payment_detail_is_owner_or_staff_only(self):
        payment = Payment.objects.create(
            booking=self.booking,
            tran_id="PAY-DETAIL",
            amount=self.booking.booking_amount,
        )
        self.client.force_authenticate(self.other_customer)

        response = self.client.get(f"/api/v1/payments/{payment.pk}/")

        self.assertEqual(response.status_code, 404)

    @patch("apps.payments.services.SSLCommerzClient.initiate_refund")
    @patch("apps.payments.services.SSLCommerzClient.query_refund")
    def test_only_admin_can_refund(self, query_refund, initiate_refund):
        payment = Payment.objects.create(
            booking=self.booking,
            tran_id="PAY-REFUND",
            amount=self.booking.booking_amount,
            status=Payment.Status.PAID,
            bank_tran_id="BANK-REFUND",
        )
        initiate_refund.return_value = {
            "status": "success",
            "refund_ref_id": "REF-API",
        }
        query_refund.return_value = {
            "status": "refunded",
            "refund_ref_id": "REF-API",
        }
        self.client.force_authenticate(self.customer)
        denied = self.client.post(
            f"/api/v1/admin/payments/{payment.pk}/refund/",
            {"amount": "10.00", "remarks": "Test"},
            format="json",
        )
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(self.admin)
        response = self.client.post(
            f"/api/v1/admin/payments/{payment.pk}/refund/",
            {"amount": f"{payment.amount:.2f}", "remarks": "Approved"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], Payment.Status.REFUNDED)
        self.assertEqual(response.json()["customer_name"], self.customer.full_name)

    def test_payment_openapi_documents_callbacks_and_refund(self):
        response = self.client.get(
            "/api/schema/",
            HTTP_ACCEPT="application/vnd.oai.openapi+json",
        )
        self.assertEqual(response.status_code, 200)
        paths = response.json()["paths"]
        self.assertIn("/api/v1/payments/initiate/", paths)
        self.assertIn("/api/v1/payments/ipn/", paths)
        self.assertIn("/api/v1/admin/payments/{payment_id}/refund/", paths)


class AdminPaymentListApiTests(PaymentSetupMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(
            email="payment-list-staff@example.com",
            password="CorrectHorseBattery9!",
            full_name="Payment List Staff",
            role=User.Role.STAFF,
        )

    def test_only_admin_can_list_payments_and_raw_response_is_not_exposed(self):
        payment = Payment.objects.create(
            booking=self.booking,
            tran_id="PAY-ADMIN-LIST",
            amount=self.booking.booking_amount,
            status=Payment.Status.FAILED,
            raw_response={"card_no": "sensitive"},
        )

        self.client.force_authenticate(self.staff)
        denied = self.client.get("/api/v1/admin/payments/")
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(self.admin)
        response = self.client.get(
            "/api/v1/admin/payments/",
            {"status": Payment.Status.FAILED, "search": "Payment Customer"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        result = response.data["results"][0]
        self.assertEqual(result["id"], str(payment.pk))
        self.assertEqual(result["customer_name"], "Payment Customer")
        self.assertEqual(result["car_title"], self.car.title)
        self.assertNotIn("raw_response", result)

    def test_payment_list_rejects_invalid_status_and_unknown_filters(self):
        self.client.force_authenticate(self.admin)
        invalid_status = self.client.get(
            "/api/v1/admin/payments/",
            {"status": "not-a-payment-state"},
        )
        self.assertEqual(invalid_status.status_code, 400)

        unknown_filter = self.client.get(
            "/api/v1/admin/payments/",
            {"raw_response": "true"},
        )
        self.assertEqual(unknown_filter.status_code, 400)
