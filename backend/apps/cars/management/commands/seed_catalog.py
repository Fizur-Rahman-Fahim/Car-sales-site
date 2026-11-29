from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.cars.models import Brand, Car, Category, Feature


class Command(BaseCommand):
    help = "Create or update realistic sample car catalog data."

    def handle(self, *args, **options):
        brands = {
            name: Brand.objects.update_or_create(
                name=name,
                defaults={"is_active": True},
            )[0]
            for name in ("Honda", "Toyota")
        }
        categories = {
            name: Category.objects.update_or_create(name=name, defaults={})[0]
            for name in ("Sedan", "SUV")
        }
        feature_names = (
            "ABS",
            "Airbags",
            "Bluetooth",
            "Climate Control",
            "Navigation",
            "Rear Camera",
            "Sunroof",
        )
        features = {
            name: Feature.objects.update_or_create(name=name, defaults={})[0]
            for name in feature_names
        }
        cars = (
            {
                "title": "Toyota Corolla Axio 2019",
                "brand": brands["Toyota"],
                "category": categories["Sedan"],
                "model_year": 2019,
                "price": Decimal("2450000.00"),
                "fuel_type": Car.FuelType.HYBRID,
                "transmission": Car.Transmission.AUTOMATIC,
                "mileage_km": 42000,
                "engine_cc": 1500,
                "color": "Pearl White",
                "condition": Car.Condition.USED,
                "description": (
                    "Fuel-efficient hybrid sedan, inspected and ready for a test drive."
                ),
                "status": Car.Status.AVAILABLE,
                "is_featured": True,
                "features": ("ABS", "Airbags", "Bluetooth", "Rear Camera"),
            },
            {
                "title": "Honda Vezel 2020",
                "brand": brands["Honda"],
                "category": categories["SUV"],
                "model_year": 2020,
                "price": Decimal("3850000.00"),
                "fuel_type": Car.FuelType.HYBRID,
                "transmission": Car.Transmission.AUTOMATIC,
                "mileage_km": 31000,
                "engine_cc": 1500,
                "color": "Modern Steel",
                "condition": Car.Condition.USED,
                "description": (
                    "Compact hybrid SUV with modern safety and comfort features."
                ),
                "status": Car.Status.AVAILABLE,
                "is_featured": True,
                "features": (
                    "ABS",
                    "Airbags",
                    "Climate Control",
                    "Navigation",
                    "Rear Camera",
                ),
            },
            {
                "title": "Toyota Harrier 2021",
                "brand": brands["Toyota"],
                "category": categories["SUV"],
                "model_year": 2021,
                "price": Decimal("6850000.00"),
                "fuel_type": Car.FuelType.PETROL,
                "transmission": Car.Transmission.AUTOMATIC,
                "mileage_km": 18500,
                "engine_cc": 2000,
                "color": "Black",
                "condition": Car.Condition.USED,
                "description": (
                    "Premium SUV with a spacious interior and panoramic sunroof."
                ),
                "status": Car.Status.BOOKED,
                "is_featured": False,
                "features": ("ABS", "Airbags", "Climate Control", "Sunroof"),
            },
        )
        for car_data in cars:
            feature_list = car_data.pop("features")
            car, _ = Car.objects.update_or_create(
                title=car_data["title"],
                defaults=car_data,
            )
            car.features.set(features[name] for name in feature_list)
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(cars)} catalog cars."))
