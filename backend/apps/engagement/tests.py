from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.cars.models import Brand, Car, Category

from .models import TestDriveRequest as DriveRequest
from .models import WishlistItem


class EngagementSetupMixin:
    def setUp(self):
        super().setUp()
        self.brand = Brand.objects.create(name="Honda")
        self.category = Category.objects.create(name="Sedan")
        self.car = Car.objects.create(
            brand=self.brand,
            category=self.category,
            title="Honda Civic 2024",
            model_year=2024,
            price="2800000.00",
            fuel_type=Car.FuelType.PETROL,
            transmission=Car.Transmission.AUTOMATIC,
            mileage_km=0,
            engine_cc=1500,
            color="White",
            condition=Car.Condition.NEW,
            description="A new sedan.",
        )
        self.other_car = Car.objects.create(
            brand=self.brand,
            category=self.category,
            title="Honda Accord 2023",
            model_year=2023,
            price="3500000.00",
            fuel_type=Car.FuelType.HYBRID,
            transmission=Car.Transmission.AUTOMATIC,
            mileage_km=1000,
            engine_cc=2000,
            color="Black",
            condition=Car.Condition.USED,
            description="A hybrid sedan.",
        )
        self.customer = User.objects.create_user(
            email="engagement@example.com",
            password="CorrectHorseBattery9!",
            full_name="Engagement Customer",
            phone="01712345678",
            is_verified=True,
        )
        self.other_customer = User.objects.create_user(
            email="engagement-other@example.com",
            password="CorrectHorseBattery9!",
            full_name="Other Customer",
            is_verified=True,
        )
        self.staff = User.objects.create_user(
            email="engagement-staff@example.com",
            password="CorrectHorseBattery9!",
            full_name="Engagement Staff",
            role=User.Role.STAFF,
        )
        self.admin = User.objects.create_user(
            email="engagement-admin@example.com",
            password="CorrectHorseBattery9!",
            full_name="Engagement Admin",
            role=User.Role.ADMIN,
        )
        self.client = APIClient()

    def create_test_drive(self, *, customer=None):
        return DriveRequest.objects.create(
            user=customer or self.customer,
            car=self.car,
            preferred_date=timezone.localdate() + timedelta(days=3),
            preferred_time_slot="Afternoon",
            phone="01712345678",
        )

    def build_test_drive_payload(self, **overrides):
        return {
            "car_id": str(self.car.pk),
            "preferred_date": (timezone.localdate() + timedelta(days=3)).isoformat(),
            "preferred_time_slot": "Afternoon",
            "phone": "01712345678",
            **overrides,
        }


class EngagementModelTests(EngagementSetupMixin, TestCase):
    def test_wishlist_has_one_item_per_customer_and_car(self):
        WishlistItem.objects.create(user=self.customer, car=self.car)

        self.assertTrue(
            WishlistItem.objects.filter(user=self.customer, car=self.car).exists()
        )


class EngagementAPITests(EngagementSetupMixin, APITestCase):
    def test_customer_can_add_list_and_remove_wishlist_items_idempotently(self):
        self.client.force_authenticate(self.customer)
        endpoint = "/api/v1/wishlist/"
        payload = {"car_id": str(self.car.pk)}

        created = self.client.post(endpoint, payload, format="json")
        repeated = self.client.post(endpoint, payload, format="json")
        listed = self.client.get(endpoint)

        self.assertEqual(created.status_code, 201)
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(listed.json()["count"], 1)
        self.assertEqual(listed.json()["results"][0]["car_slug"], self.car.slug)
        self.assertEqual(WishlistItem.objects.count(), 1)

        removed = self.client.delete(f"{endpoint}{self.car.pk}/")

        self.assertEqual(removed.status_code, 204)
        self.assertFalse(WishlistItem.objects.exists())

    def test_wishlist_is_private_and_hidden_cars_cannot_be_added(self):
        self.client.force_authenticate(self.customer)
        self.client.post(
            "/api/v1/wishlist/",
            {"car_id": str(self.car.pk)},
            format="json",
        )
        self.client.force_authenticate(self.other_customer)

        self.assertEqual(self.client.get("/api/v1/wishlist/").json()["count"], 0)
        self.assertEqual(
            self.client.delete(f"/api/v1/wishlist/{self.car.pk}/").status_code,
            404,
        )

        self.car.status = Car.Status.HIDDEN
        self.car.save(update_fields=("status", "updated_at"))
        hidden = self.client.post(
            "/api/v1/wishlist/",
            {"car_id": str(self.car.pk)},
            format="json",
        )
        self.assertEqual(hidden.status_code, 404)

    def test_only_customers_can_use_wishlist(self):
        self.client.force_authenticate(self.staff)

        response = self.client.get("/api/v1/wishlist/")

        self.assertEqual(response.status_code, 403)

    def test_customer_can_request_and_list_test_drives(self):
        self.client.force_authenticate(self.customer)

        created = self.client.post(
            "/api/v1/test-drives/",
            self.build_test_drive_payload(),
            format="json",
        )
        listed = self.client.get("/api/v1/test-drives/")

        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["status"], DriveRequest.Status.PENDING)
        self.assertNotIn("admin_note", created.json())
        self.assertEqual(listed.json()["count"], 1)
        self.assertEqual(listed.json()["results"][0]["car_slug"], self.car.slug)

    def test_test_drive_rejects_past_dates_invalid_phone_and_unavailable_cars(self):
        self.client.force_authenticate(self.customer)
        past_date = self.client.post(
            "/api/v1/test-drives/",
            self.build_test_drive_payload(
                preferred_date=(timezone.localdate() - timedelta(days=1)).isoformat()
            ),
            format="json",
        )
        invalid_phone = self.client.post(
            "/api/v1/test-drives/",
            self.build_test_drive_payload(phone="not-a-phone"),
            format="json",
        )
        self.car.status = Car.Status.BOOKED
        self.car.save(update_fields=("status", "updated_at"))
        unavailable = self.client.post(
            "/api/v1/test-drives/",
            self.build_test_drive_payload(),
            format="json",
        )

        self.assertEqual(past_date.status_code, 400)
        self.assertEqual(invalid_phone.status_code, 400)
        self.assertEqual(unavailable.status_code, 409)

    def test_customer_can_cancel_own_test_drive_but_not_another_customer_request(self):
        test_drive = self.create_test_drive()
        self.client.force_authenticate(self.other_customer)

        foreign = self.client.patch(
            f"/api/v1/test-drives/{test_drive.pk}/",
            {"status": DriveRequest.Status.CANCELLED},
            format="json",
        )
        self.assertEqual(foreign.status_code, 404)

        self.client.force_authenticate(self.customer)
        cancelled = self.client.patch(
            f"/api/v1/test-drives/{test_drive.pk}/",
            {"status": DriveRequest.Status.CANCELLED},
            format="json",
        )
        repeated = self.client.patch(
            f"/api/v1/test-drives/{test_drive.pk}/",
            {"status": DriveRequest.Status.CANCELLED},
            format="json",
        )

        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.json()["status"], DriveRequest.Status.CANCELLED)
        self.assertEqual(repeated.status_code, 409)

    def test_staff_can_approve_then_complete_test_drive_and_add_admin_note(self):
        test_drive = self.create_test_drive()
        self.client.force_authenticate(self.staff)

        approved = self.client.patch(
            f"/api/v1/test-drives/{test_drive.pk}/",
            {
                "status": DriveRequest.Status.APPROVED,
                "admin_note": "Confirmed for the requested time.",
            },
            format="json",
        )
        completed = self.client.patch(
            f"/api/v1/test-drives/{test_drive.pk}/",
            {"status": DriveRequest.Status.COMPLETED},
            format="json",
        )

        self.assertEqual(approved.status_code, 200)
        self.assertEqual(
            approved.json()["admin_note"],
            "Confirmed for the requested time.",
        )
        self.assertEqual(completed.json()["status"], DriveRequest.Status.COMPLETED)
        test_drive.refresh_from_db()
        self.assertEqual(test_drive.admin_note, "Confirmed for the requested time.")

        self.client.force_authenticate(self.customer)
        listed = self.client.get("/api/v1/test-drives/")
        self.assertNotIn("admin_note", listed.json()["results"][0])

    def test_staff_can_filter_test_drive_requests_by_validated_status(self):
        pending = self.create_test_drive()
        approved = self.create_test_drive(customer=self.other_customer)
        approved.status = DriveRequest.Status.APPROVED
        approved.save(update_fields=("status",))
        self.client.force_authenticate(self.staff)

        response = self.client.get(
            "/api/v1/test-drives/",
            {"status": DriveRequest.Status.APPROVED},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], str(approved.pk))
        self.assertNotEqual(response.data["results"][0]["id"], str(pending.pk))

        invalid = self.client.get("/api/v1/test-drives/", {"status": "unknown"})
        self.assertEqual(invalid.status_code, 400)

    def test_staff_cannot_create_a_request_or_jump_to_completed(self):
        self.client.force_authenticate(self.staff)
        created = self.client.post(
            "/api/v1/test-drives/",
            self.build_test_drive_payload(),
            format="json",
        )
        test_drive = self.create_test_drive()
        invalid_transition = self.client.patch(
            f"/api/v1/test-drives/{test_drive.pk}/",
            {"status": DriveRequest.Status.COMPLETED},
            format="json",
        )

        self.assertEqual(created.status_code, 403)
        self.assertEqual(invalid_transition.status_code, 409)

    def test_openapi_documents_customer_engagement_routes(self):
        response = self.client.get(
            "/api/schema/",
            HTTP_ACCEPT="application/vnd.oai.openapi+json",
        )

        self.assertEqual(response.status_code, 200)
        paths = response.json()["paths"]
        self.assertIn("/api/v1/wishlist/", paths)
        self.assertIn("/api/v1/test-drives/", paths)
