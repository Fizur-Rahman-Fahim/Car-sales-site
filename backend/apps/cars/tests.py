import json
from decimal import Decimal
from io import BytesIO, StringIO
from unittest.mock import PropertyMock, patch

from cloudinary import CloudinaryResource
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from PIL import Image
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User

from . import services
from .models import Brand, Car, CarImage, Category, Feature
from .serializers import CarImageSerializer


def image_upload(*, image_format="PNG", size=(10, 10), name="image.png"):
    data = BytesIO()
    Image.new("RGB", size, color="red").save(data, format=image_format)
    return SimpleUploadedFile(
        name,
        data.getvalue(),
        content_type=f"image/{image_format.lower()}",
    )


class CatalogSetupMixin:
    def create_car(self, **overrides):
        values = {
            "brand": self.brand,
            "category": self.category,
            "title": "Toyota Corolla 2020",
            "model_year": 2020,
            "price": Decimal("2500000.00"),
            "fuel_type": Car.FuelType.HYBRID,
            "transmission": Car.Transmission.AUTOMATIC,
            "mileage_km": 35000,
            "engine_cc": 1500,
            "color": "White",
            "condition": Car.Condition.USED,
            "description": "A well-maintained hybrid sedan.",
            "status": Car.Status.AVAILABLE,
        }
        values.update(overrides)
        return Car.objects.create(**values)

    def setUp(self):
        super().setUp()
        self.brand = Brand.objects.create(name="Toyota")
        self.category = Category.objects.create(name="Sedan")
        self.feature = Feature.objects.create(name="ABS")


class CatalogAPITests(CatalogSetupMixin, APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.client = APIClient()
        self.customer = User.objects.create_user(
            email="customer@example.com",
            password="CorrectHorseBattery9!",
            full_name="Catalog Customer",
        )
        self.staff = User.objects.create_user(
            email="staff@example.com",
            password="CorrectHorseBattery9!",
            full_name="Catalog Staff",
            role=User.Role.STAFF,
        )
        self.admin = User.objects.create_user(
            email="admin@example.com",
            password="CorrectHorseBattery9!",
            full_name="Catalog Admin",
            role=User.Role.ADMIN,
        )

    def test_public_catalog_filters_searches_orders_and_paginates(self):
        self.create_car(title="Toyota Corolla 2020", price="1500000.00")
        self.create_car(
            title="Honda Civic 2022",
            model_year=2022,
            price="3500000.00",
            fuel_type=Car.FuelType.PETROL,
            status=Car.Status.BOOKED,
        )
        matching = self.create_car(
            title="Toyota Axio 2018",
            model_year=2018,
            price="2200000.00",
            is_featured=True,
        )
        highest = self.create_car(
            title="Toyota Prius 2019",
            model_year=2019,
            price="2700000.00",
            is_featured=True,
        )

        response = self.client.get(
            f"/api/v1/cars/?search=Toyota&brand={self.brand.pk}"
            f"&category={self.category.pk}&fuel_type=hybrid"
            "&transmission=automatic&condition=used&status=available"
            "&min_price=2000000&max_price=3000000&min_year=2018"
            "&max_year=2020&is_featured=true&ordering=-price&page_size=1"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 2)
        self.assertEqual(response.json()["results"][0]["id"], str(highest.pk))
        next_page = self.client.get(response.json()["next"])
        self.assertIn(
            str(matching.pk),
            {result["id"] for result in next_page.json()["results"]},
        )

    def test_public_catalog_shows_booked_and_sold_but_hides_hidden_and_deleted(self):
        available = self.create_car()
        booked = self.create_car(title="Booked Car", status=Car.Status.BOOKED)
        sold = self.create_car(title="Sold Car", status=Car.Status.SOLD)
        self.create_car(title="Hidden Car", status=Car.Status.HIDDEN)
        deleted = self.create_car(title="Deleted Car")
        deleted.soft_delete()

        response = self.client.get("/api/v1/cars/")

        self.assertEqual(response.status_code, 200)
        ids = {car["id"] for car in response.json()["results"]}
        self.assertEqual(ids, {str(available.pk), str(booked.pk), str(sold.pk)})
        deleted_detail = self.client.get(f"/api/v1/cars/{deleted.slug}/")
        self.assertEqual(deleted_detail.status_code, 404)
        self.assertEqual(deleted_detail.json()["error"]["code"], "not_found")

    def test_catalog_detail_includes_related_brand_category_features_and_images(self):
        car = self.create_car()
        car.features.add(self.feature)

        response = self.client.get(f"/api/v1/cars/{car.slug}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["brand_name"], "Toyota")
        self.assertEqual(response.json()["category_name"], "Sedan")
        self.assertEqual(response.json()["features"], [self.feature.pk])
        self.assertEqual(response.json()["images"], [])

    def test_customer_cannot_create_catalog_items(self):
        self.client.force_authenticate(self.customer)

        response = self.client.post(
            "/api/v1/cars/",
            {"title": "Forbidden Car"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_staff_can_create_car_but_only_admin_can_soft_delete(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            "/api/v1/cars/",
            {
                "brand": self.brand.pk,
                "category": self.category.pk,
                "title": "Honda Civic 2022",
                "model_year": 2022,
                "price": "3200000.00",
                "fuel_type": Car.FuelType.PETROL,
                "transmission": Car.Transmission.AUTOMATIC,
                "mileage_km": 20000,
                "engine_cc": 1500,
                "color": "Black",
                "condition": Car.Condition.USED,
                "description": "A tested staff-created car.",
                "features": [self.feature.pk],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        created = Car.objects.get(slug=response.json()["slug"])
        self.assertEqual(created.created_by, self.staff)
        self.assertEqual(list(created.features.all()), [self.feature])

        denied = self.client.delete(f"/api/v1/cars/{created.slug}/")
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(self.admin)
        deleted = self.client.delete(f"/api/v1/cars/{created.slug}/")
        self.assertEqual(deleted.status_code, 204)
        created.refresh_from_db()
        self.assertTrue(created.is_deleted)
        self.assertIsNotNone(created.deleted_at)

    def test_staff_can_hide_available_car_but_cannot_set_booking_managed_states(self):
        self.client.force_authenticate(self.staff)
        car = self.create_car()

        hidden = self.client.patch(
            f"/api/v1/cars/{car.slug}/",
            {"status": Car.Status.HIDDEN},
            format="json",
        )
        self.assertEqual(hidden.status_code, 200)
        self.assertEqual(hidden.json()["status"], Car.Status.HIDDEN)

        available = self.client.patch(
            f"/api/v1/cars/{car.slug}/",
            {"status": Car.Status.AVAILABLE},
            format="json",
        )
        self.assertEqual(available.status_code, 200)

        booked = self.client.patch(
            f"/api/v1/cars/{car.slug}/",
            {"status": Car.Status.BOOKED},
            format="json",
        )
        sold = self.client.patch(
            f"/api/v1/cars/{car.slug}/",
            {"status": Car.Status.SOLD},
            format="json",
        )
        self.assertEqual(booked.status_code, 400)
        self.assertEqual(sold.status_code, 400)

        car.status = Car.Status.SOLD
        car.save(update_fields=("status",))
        invalid_restore = self.client.patch(
            f"/api/v1/cars/{car.slug}/",
            {"status": Car.Status.AVAILABLE},
            format="json",
        )
        self.assertEqual(invalid_restore.status_code, 400)

    def test_reference_catalog_is_public_read_and_staff_writable(self):
        public = self.client.get("/api/v1/brands/")
        self.assertEqual(public.status_code, 200)
        self.assertEqual(public.json()["results"][0]["name"], "Toyota")

        self.client.force_authenticate(self.staff)
        created = self.client.post(
            "/api/v1/categories/",
            {"name": "Hatchback"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertTrue(Category.objects.filter(slug=created.json()["slug"]).exists())

    def test_inactive_brand_is_hidden_from_public_but_visible_to_staff(self):
        inactive = Brand.objects.create(name="Inactive Brand", is_active=False)

        public = self.client.get("/api/v1/brands/")
        self.assertNotIn(
            inactive.name, [item["name"] for item in public.json()["results"]]
        )

        self.client.force_authenticate(self.staff)
        staff_response = self.client.get("/api/v1/brands/")
        self.assertIn(
            inactive.name,
            [item["name"] for item in staff_response.json()["results"]],
        )

    def test_related_catalog_queries_do_not_grow_per_car(self):
        self.create_car(title="Toyota Corolla 2020").features.add(self.feature)
        self.create_car(title="Toyota Axio 2019").features.add(self.feature)

        with self.assertNumQueries(4):
            response = self.client.get("/api/v1/cars/")

        self.assertEqual(response.status_code, 200)

    def test_image_validation_accepts_webp_and_rejects_invalid_or_oversized_files(self):
        webp = image_upload(image_format="WEBP", name="photo.webp")
        serializer = CarImageSerializer(data={"image": webp})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertTrue(serializer.validated_data["image"].name.endswith(".webp"))

        invalid = SimpleUploadedFile(
            "fake.jpg",
            b"not an image",
            content_type="image/jpeg",
        )
        serializer = CarImageSerializer(data={"image": invalid})
        self.assertFalse(serializer.is_valid())

        too_large = SimpleUploadedFile(
            "large.png",
            b"x" * (3 * 1024 * 1024 + 1),
            content_type="image/png",
        )
        serializer = CarImageSerializer(data={"image": too_large})
        self.assertFalse(serializer.is_valid())
        self.assertIn("3 MB or smaller", str(serializer.errors))

    def test_staff_can_list_car_images_and_image_endpoint_is_documented(self):
        car = self.create_car()
        self.client.force_authenticate(self.staff)
        response = self.client.get(f"/api/v1/cars/{car.slug}/images/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

        image = CarImage.objects.create(car=car, image="cars/catalog-test.jpg")
        delete_response = self.client.delete(
            f"/api/v1/cars/{car.slug}/images/{image.pk}/"
        )
        self.assertEqual(delete_response.status_code, 204)
        self.assertFalse(CarImage.objects.filter(pk=image.pk).exists())

        schema = self.client.get(
            "/api/schema/",
            HTTP_ACCEPT="application/vnd.oai.openapi+json",
        )
        self.assertEqual(schema.status_code, 200)
        schema_document = json.loads(schema.content)
        self.assertIn("/api/v1/cars/{slug}/images/", schema_document["paths"])
        self.assertIn(
            "/api/v1/cars/{slug}/images/{image_id}/", schema_document["paths"]
        )

    @patch(
        "cloudinary.CloudinaryResource.url",
        new_callable=PropertyMock,
        return_value="https://images.example.test/cars/image.png",
    )
    @patch(
        "cloudinary.models.uploader.upload_resource",
        return_value=CloudinaryResource(
            public_id="cars/image",
            version="123",
            format="png",
            type="upload",
            resource_type="image",
        ),
    )
    def test_staff_can_upload_valid_car_image(self, upload_resource, _image_url):
        car = self.create_car()
        self.client.force_authenticate(self.staff)

        response = self.client.post(
            f"/api/v1/cars/{car.slug}/images/",
            {"image": image_upload(), "is_primary": True},
            format="multipart",
        )

        self.assertEqual(response.status_code, 201, response.content)
        self.assertTrue(response.json()["is_primary"])
        upload_resource.assert_called_once()

    def test_only_staff_can_change_reference_data(self):
        self.client.force_authenticate(self.customer)
        response = self.client.patch(
            f"/api/v1/brands/{self.brand.slug}/",
            {"name": "Changed"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)


class CatalogServiceTests(CatalogSetupMixin, TestCase):
    def test_reference_item_services_create_update_and_delete(self):
        created = services.create_catalog_item(Category, {"name": "Coupe"})
        updated = services.update_catalog_item(created, {"name": "Sport Coupe"})
        self.assertEqual(updated.name, "Sport Coupe")

        services.delete_catalog_item(updated)
        self.assertFalse(Category.objects.filter(pk=updated.pk).exists())

    def test_reference_item_delete_reports_protected_brand(self):
        self.create_car()

        with self.assertRaisesMessage(ValidationError, "cannot be deleted"):
            services.delete_catalog_item(self.brand)

    def test_create_and_update_car_services_manage_features(self):
        car = services.create_car(
            {
                "brand": self.brand,
                "category": self.category,
                "title": "Service-created vehicle",
                "model_year": 2021,
                "price": Decimal("3100000.00"),
                "fuel_type": Car.FuelType.PETROL,
                "transmission": Car.Transmission.MANUAL,
                "mileage_km": 18000,
                "engine_cc": 1600,
                "color": "Silver",
                "condition": Car.Condition.USED,
                "description": "Created by the service layer.",
                "features": [self.feature],
            },
            created_by=None,
        )
        services.update_car(car, {"title": "Updated service vehicle", "features": []})

        car.refresh_from_db()
        self.assertEqual(car.title, "Updated service vehicle")
        self.assertFalse(car.features.exists())

    def test_creating_primary_image_clears_previous_primary(self):
        car = self.create_car()
        existing = CarImage.objects.create(
            car=car,
            image="cars/old.jpg",
            is_primary=True,
        )

        with patch("apps.cars.services.CarImage.objects.create") as create_image:
            create_image.return_value = CarImage(
                car=car,
                image="cars/new.jpg",
                is_primary=True,
            )
            services.create_car_image(
                car,
                {
                    "image": "cars/new.jpg",
                    "is_primary": True,
                },
            )

        existing.refresh_from_db()
        self.assertFalse(existing.is_primary)

    def test_car_image_limit_is_enforced_by_service(self):
        car = self.create_car()
        CarImage.objects.bulk_create(
            [CarImage(car=car, image=f"cars/{index}.jpg") for index in range(5)]
        )

        with self.assertRaisesMessage(ValidationError, "at most 5 images"):
            services.create_car_image(car, {"image": "cars/extra.jpg"})

    def test_delete_image_rejects_image_from_another_car(self):
        first_car = self.create_car()
        other_car = self.create_car(title="Other car")
        image = CarImage.objects.create(car=other_car, image="cars/other.jpg")

        with self.assertRaisesMessage(ValidationError, "does not belong"):
            services.delete_car_image(first_car, image)

    def test_delete_car_image_removes_owned_image(self):
        car = self.create_car()
        image = CarImage.objects.create(car=car, image="cars/remove.jpg")

        services.delete_car_image(car, image)

        self.assertFalse(CarImage.objects.filter(pk=image.pk).exists())


class CatalogSeedCommandTests(TestCase):
    def test_seed_catalog_is_repeatable(self):
        call_command("seed_catalog", stdout=StringIO())
        first_counts = (
            Brand.objects.count(),
            Category.objects.count(),
            Feature.objects.count(),
            Car.objects.count(),
        )

        call_command("seed_catalog", stdout=StringIO())

        self.assertEqual(
            first_counts,
            (
                Brand.objects.count(),
                Category.objects.count(),
                Feature.objects.count(),
                Car.objects.count(),
            ),
        )
        self.assertEqual(Car.objects.count(), 3)
