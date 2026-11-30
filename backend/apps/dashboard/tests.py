from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.cars.models import Brand, Car, Category
from apps.payments.models import Payment


class DashboardStatsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(
            email="dashboard-staff@example.com",
            password="CorrectHorseBattery9!",
            full_name="Dashboard Staff",
            role=User.Role.STAFF,
        )
        self.customer = User.objects.create_user(
            email="dashboard-customer@example.com",
            password="CorrectHorseBattery9!",
            full_name="Dashboard Customer",
        )
        brand = Brand.objects.create(name="Dashboard Motors")
        category = Category.objects.create(name="Dashboard Sedan")
        self.car = Car.objects.create(
            brand=brand,
            category=category,
            title="Dashboard Car",
            model_year=2024,
            price=Decimal("1000000.00"),
            fuel_type=Car.FuelType.PETROL,
            transmission=Car.Transmission.AUTOMATIC,
            mileage_km=100,
            color="Blue",
            condition=Car.Condition.USED,
            description="Dashboard test inventory.",
            status=Car.Status.AVAILABLE,
        )
        booking = Booking.objects.create(
            user=self.customer,
            car=self.car,
            status=Booking.Status.CONFIRMED,
            price_snapshot=Decimal("1000000.00"),
            booking_percentage=Decimal("15.00"),
            booking_amount=Decimal("150000.00"),
            remaining_amount=Decimal("850000.00"),
            expires_at="2030-01-01T00:00:00Z",
        )
        Payment.objects.create(
            booking=booking,
            tran_id="DASHBOARD-PAID-001",
            amount=Decimal("150000.00"),
            status=Payment.Status.PAID,
            paid_at="2025-01-01T00:00:00Z",
        )

    def test_staff_can_read_aggregate_stats_without_customer_details(self):
        self.client.force_authenticate(self.staff)

        response = self.client.get("/api/v1/admin/dashboard/stats/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["inventory"]["available"], 1)
        self.assertEqual(response.data["bookings"]["confirmed"], 1)
        self.assertEqual(response.data["users"]["customer"], 1)
        self.assertEqual(response.data["payments"]["gross_paid"], "150000.00")
        self.assertEqual(len(response.data["monthly_paid_sales"]), 12)
        self.assertNotIn("email", response.data)

    def test_dashboard_requires_staff_or_admin(self):
        self.client.force_authenticate(self.customer)
        self.assertEqual(
            self.client.get("/api/v1/admin/dashboard/stats/").status_code,
            403,
        )

        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.get("/api/v1/admin/dashboard/stats/").status_code,
            401,
        )
