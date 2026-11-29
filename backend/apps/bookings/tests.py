from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch

from django.core import mail
from django.db import IntegrityError, close_old_connections, connection, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.cars.models import Brand, Car, Category
from apps.core.exceptions import DomainConflict
from apps.core.models import AuditLog
from apps.payments.models import Payment

from . import services
from .models import Booking


class BookingSetupMixin:
    def setUp(self):
        super().setUp()
        self.brand = Brand.objects.create(name="Toyota")
        self.category = Category.objects.create(name="Sedan")
        self.car = self.make_car()
        self.customer = User.objects.create_user(
            email="booking@example.com",
            password="CorrectHorseBattery9!",
            full_name="Booking Customer",
            phone="01712345678",
            is_verified=True,
        )
        self.other_customer = User.objects.create_user(
            email="other-booking@example.com",
            password="CorrectHorseBattery9!",
            full_name="Other Customer",
            is_verified=True,
        )
        self.staff = User.objects.create_user(
            email="booking-staff@example.com",
            password="CorrectHorseBattery9!",
            full_name="Booking Staff",
            role=User.Role.STAFF,
        )
        self.admin = User.objects.create_user(
            email="booking-admin@example.com",
            password="CorrectHorseBattery9!",
            full_name="Booking Admin",
            role=User.Role.ADMIN,
        )

    def make_car(self, **overrides):
        data = {
            "brand": self.brand,
            "category": self.category,
            "title": "Toyota Corolla Axio 2019",
            "model_year": 2019,
            "price": Decimal("2450000.00"),
            "fuel_type": Car.FuelType.HYBRID,
            "transmission": Car.Transmission.AUTOMATIC,
            "mileage_km": 45000,
            "engine_cc": 1500,
            "color": "White",
            "condition": Car.Condition.USED,
            "description": "A well-maintained hybrid sedan.",
        }
        data.update(overrides)
        return Car.objects.create(**data)

    def create_confirmed_booking(self, *, customer=None, price=None):
        customer = customer or self.customer
        car = self.make_car(
            title=f"Confirmed vehicle {Booking.objects.count()}",
            price=price or Decimal("2450000.00"),
            status=Car.Status.AVAILABLE,
        )
        booking = services.create_booking(customer, car.pk)
        booking.status = Booking.Status.CONFIRMED
        booking.confirmed_at = timezone.now()
        booking.save(update_fields=("status", "confirmed_at", "updated_at"))
        car.status = Car.Status.BOOKED
        car.save(update_fields=("status", "updated_at"))
        payment = Payment.objects.create(
            booking=booking,
            tran_id=f"PAY-{booking.pk.hex[:24]}",
            amount=booking.booking_amount,
            status=Payment.Status.PAID,
            bank_tran_id=f"BANK-{booking.pk.hex[:12]}",
            store_amount=booking.booking_amount - Decimal("25.00"),
            gateway_fee=Decimal("25.00"),
            paid_at=timezone.now(),
        )
        return booking, car, payment


@override_settings(
    BOOKING_PERCENTAGE=Decimal("15.00"),
    BOOKING_PAYMENT_WINDOW_MINUTES=30,
    SSLCOMMERZ_MIN_AMOUNT=Decimal("10.00"),
    SSLCOMMERZ_MAX_AMOUNT=Decimal("500000.00"),
)
class BookingServiceTests(BookingSetupMixin, TestCase):
    def test_booking_uses_rounded_server_price_snapshot_and_locks_car(self):
        car = self.make_car(price=Decimal("1000000.05"))

        booking = services.create_booking(self.customer, car.pk)

        self.assertEqual(booking.price_snapshot, Decimal("1000000.05"))
        self.assertEqual(booking.booking_percentage, Decimal("15.00"))
        self.assertEqual(booking.booking_amount, Decimal("150000.01"))
        self.assertEqual(booking.remaining_amount, Decimal("850000.04"))
        self.assertAlmostEqual(
            (booking.expires_at - timezone.now()).total_seconds(),
            1800,
            delta=2,
        )
        car.refresh_from_db()
        self.assertEqual(car.status, Car.Status.BOOKED)
        self.assertTrue(
            AuditLog.objects.filter(
                action="booking.created",
                target_id=str(booking.pk),
            ).exists()
        )

    def test_booking_advance_is_capped_at_gateway_maximum(self):
        car = self.make_car(price=Decimal("6000000.00"))

        booking = services.create_booking(self.customer, car.pk)

        self.assertEqual(booking.booking_percentage, Decimal("15.00"))
        self.assertEqual(booking.booking_amount, Decimal("500000.00"))
        self.assertEqual(booking.remaining_amount, Decimal("5500000.00"))

    def test_unverified_customer_cannot_create_booking(self):
        self.customer.is_verified = False
        self.customer.save(update_fields=("is_verified",))
        client = APIClient()
        client.force_authenticate(self.customer)

        response = client.post(
            "/api/v1/bookings/",
            {"car_id": str(self.car.pk)},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.car.status, Car.Status.AVAILABLE)

    def test_non_customer_cannot_create_booking(self):
        client = APIClient()
        client.force_authenticate(self.staff)

        response = client.post(
            "/api/v1/bookings/",
            {"car_id": str(self.car.pk)},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.car.status, Car.Status.AVAILABLE)

    def test_car_can_have_only_one_active_booking(self):
        services.create_booking(self.customer, self.car.pk)

        with self.assertRaisesMessage(DomainConflict, "Car is not available"):
            services.create_booking(self.other_customer, self.car.pk)

        duplicate = Booking(
            user=self.other_customer,
            car=self.car,
            status=Booking.Status.PENDING_PAYMENT,
            price_snapshot=self.car.price,
            booking_percentage=Decimal("15.00"),
            booking_amount=Decimal("10.00"),
            remaining_amount=self.car.price - Decimal("10.00"),
            expires_at=timezone.now(),
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                duplicate.save()

    def test_expiry_marks_booking_expired_and_releases_car(self):
        booking = services.create_booking(self.customer, self.car.pk)
        booking.expires_at = timezone.now() - timedelta(minutes=1)
        booking.save(update_fields=("expires_at", "updated_at"))

        with patch("apps.bookings.services._enqueue_booking_update") as email_task:
            with self.captureOnCommitCallbacks(execute=True):
                expired_count = services.expire_due_bookings()

        booking.refresh_from_db()
        self.car.refresh_from_db()
        self.assertEqual(expired_count, 1)
        self.assertEqual(booking.status, Booking.Status.EXPIRED)
        self.assertEqual(self.car.status, Car.Status.AVAILABLE)
        email_task.assert_called_once_with(str(booking.pk))

    def test_customer_cancel_pending_booking_releases_car(self):
        booking = services.create_booking(self.customer, self.car.pk)

        with patch("apps.bookings.services._enqueue_booking_update"):
            with self.captureOnCommitCallbacks(execute=True):
                cancelled = services.cancel_booking(
                    booking.pk,
                    self.customer,
                    reason="Changed my mind",
                )

        self.car.refresh_from_db()
        self.assertEqual(cancelled.status, Booking.Status.CANCELLED)
        self.assertEqual(cancelled.cancel_reason, "Changed my mind")
        self.assertEqual(self.car.status, Car.Status.AVAILABLE)

    def test_customer_cancel_within_48_hours_marks_net_refund_pending(self):
        booking, car, payment = self.create_confirmed_booking()

        with patch("apps.bookings.services._enqueue_booking_update"):
            services.cancel_booking(booking.pk, self.customer, reason="Cancel")

        booking.refresh_from_db()
        payment.refresh_from_db()
        car.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CANCELLED)
        self.assertEqual(payment.status, Payment.Status.REFUND_PENDING)
        self.assertEqual(
            payment.refund_amount,
            payment.amount - Decimal("25.00"),
        )
        self.assertEqual(payment.refund_status, "awaiting_approval")
        self.assertEqual(car.status, Car.Status.AVAILABLE)

    def test_customer_cannot_cancel_after_48_hours_but_admin_can(self):
        booking, car, payment = self.create_confirmed_booking()
        payment.paid_at = timezone.now() - timedelta(hours=49)
        payment.save(update_fields=("paid_at", "updated_at"))

        with self.assertRaisesMessage(DomainConflict, "48-hour"):
            services.cancel_booking(booking.pk, self.customer)

        cancelled = services.cancel_booking(booking.pk, self.admin)
        self.assertEqual(cancelled.status, Booking.Status.CANCELLED)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PAID)
        car.refresh_from_db()
        self.assertEqual(car.status, Car.Status.AVAILABLE)

    def test_staff_cannot_override_confirmed_cancellation_window(self):
        booking, _car, _payment = self.create_confirmed_booking()

        with self.assertRaisesMessage(PermissionDenied, "Only an admin"):
            services.cancel_booking(booking.pk, self.staff)

    def test_completion_marks_car_sold_and_rejects_invalid_transition(self):
        booking, car, _payment = self.create_confirmed_booking()

        completed = services.complete_booking(booking.pk, self.staff)

        self.assertEqual(completed.status, Booking.Status.COMPLETED)
        car.refresh_from_db()
        self.assertEqual(car.status, Car.Status.SOLD)
        with self.assertRaisesMessage(
            DomainConflict,
            "Only confirmed bookings",
        ):
            services.complete_booking(booking.pk, self.staff)


@skipUnless(
    connection.features.has_select_for_update,
    "Concurrent reservation requires database row-lock support.",
)
class BookingConcurrencyTests(BookingSetupMixin, TransactionTestCase):
    def test_only_one_concurrent_customer_can_reserve_a_car(self):
        barrier = Barrier(2)

        def reserve(user_id):
            close_old_connections()
            try:
                user = User.objects.get(pk=user_id)
                barrier.wait(timeout=10)
                services.create_booking(user, self.car.pk)
                return "created"
            except DomainConflict:
                return "conflict"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(
                executor.map(reserve, (self.customer.pk, self.other_customer.pk))
            )

        self.assertCountEqual(results, ("created", "conflict"))
        self.assertEqual(
            Booking.objects.filter(
                car=self.car,
                status__in=(Booking.Status.PENDING_PAYMENT, Booking.Status.CONFIRMED),
            ).count(),
            1,
        )


class BookingAPITests(BookingSetupMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()

    def test_customer_creates_and_lists_only_own_bookings(self):
        self.client.force_authenticate(self.customer)
        create = self.client.post(
            "/api/v1/bookings/",
            {"car_id": str(self.car.pk)},
            format="json",
        )
        self.assertEqual(create.status_code, 201)
        self.assertEqual(create.json()["booking_amount"], "367500.00")

        own_list = self.client.get("/api/v1/bookings/")
        self.assertEqual(own_list.status_code, 200)
        self.assertEqual(own_list.json()["count"], 1)

        self.client.force_authenticate(self.other_customer)
        other_list = self.client.get("/api/v1/bookings/")
        self.assertEqual(other_list.json()["count"], 0)
        foreign_detail = self.client.get(f"/api/v1/bookings/{create.json()['id']}/")
        self.assertEqual(foreign_detail.status_code, 404)

    def test_booking_status_filter_is_validated(self):
        self.client.force_authenticate(self.customer)

        response = self.client.get("/api/v1/bookings/?status=made-up")

        self.assertEqual(response.status_code, 400)

    def test_booking_invoice_is_owner_and_staff_only(self):
        booking, _car, _payment = self.create_confirmed_booking()
        with patch(
            "apps.bookings.views.create_invoice_pdf",
            return_value=b"%PDF-test",
        ):
            self.client.force_authenticate(self.customer)
            customer_response = self.client.get(
                f"/api/v1/bookings/{booking.pk}/invoice/"
            )
            self.assertEqual(customer_response.status_code, 200)
            self.assertEqual(customer_response["Content-Type"], "application/pdf")

            self.client.force_authenticate(self.other_customer)
            foreign_response = self.client.get(
                f"/api/v1/bookings/{booking.pk}/invoice/"
            )
            self.assertEqual(foreign_response.status_code, 404)

            self.client.force_authenticate(self.staff)
            staff_response = self.client.get(f"/api/v1/bookings/{booking.pk}/invoice/")
            self.assertEqual(staff_response.status_code, 200)

    def test_confirmation_email_contains_invoice_attachment(self):
        booking, _car, _payment = self.create_confirmed_booking()
        with patch(
            "apps.bookings.tasks.create_invoice_pdf",
            return_value=b"%PDF-test",
        ):
            from .tasks import send_booking_confirmation

            send_booking_confirmation.run(str(booking.pk))
            send_booking_confirmation.run(str(booking.pk))

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.customer.email])
        self.assertIn("confirmed", mail.outbox[0].subject.lower())
        self.assertEqual(mail.outbox[0].attachments[0][0], f"{booking.booking_no}.pdf")

    def test_booking_status_email_is_idempotent(self):
        booking = services.create_booking(self.customer, self.car.pk)
        services.cancel_booking(booking.pk, self.customer, reason="Changed plans")
        from .tasks import send_booking_status_email

        send_booking_status_email.run(str(booking.pk))
        send_booking_status_email.run(str(booking.pk))

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.customer.email])

    def test_refund_notice_is_idempotent(self):
        booking, _car, payment = self.create_confirmed_booking()
        payment.status = Payment.Status.REFUNDED
        payment.refund_amount = Decimal("100.00")
        payment.save(update_fields=("status", "refund_amount", "updated_at"))
        from apps.payments.tasks import send_refund_notice

        send_refund_notice.run(str(payment.pk))
        send_refund_notice.run(str(payment.pk))

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [booking.user.email])
