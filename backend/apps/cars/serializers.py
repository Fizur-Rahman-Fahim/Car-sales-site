import uuid

from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

from . import services
from .models import Brand, Car, CarImage, Category, Feature

MAX_IMAGE_BYTES = 3 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


class ImageValidationMixin:
    def validate_image(self, image):
        if image.size > MAX_IMAGE_BYTES:
            raise serializers.ValidationError("Image must be 3 MB or smaller.")
        try:
            with Image.open(image) as uploaded:
                image_format = uploaded.format
                if image_format not in ALLOWED_IMAGE_FORMATS:
                    raise serializers.ValidationError(
                        "Image must be a JPEG, PNG, or WebP file."
                    )
                uploaded.verify()
        except (
            UnidentifiedImageError,
            Image.DecompressionBombError,
            OSError,
        ) as exc:
            raise serializers.ValidationError("Upload a valid image file.") from exc
        extension = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}[image_format]
        image.name = f"{uuid.uuid4().hex}{extension}"
        image.seek(0)
        return image


class BrandSerializer(ImageValidationMixin, serializers.ModelSerializer):
    logo = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Brand
        fields = ("id", "name", "slug", "logo", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "slug", "created_at", "updated_at")

    def validate_logo(self, image):
        if image is None:
            return image
        return self.validate_image(image)

    def create(self, validated_data):
        return services.create_catalog_item(Brand, validated_data)

    def update(self, instance, validated_data):
        return services.update_catalog_item(instance, validated_data)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug", "created_at", "updated_at")
        read_only_fields = ("id", "slug", "created_at", "updated_at")

    def create(self, validated_data):
        return services.create_catalog_item(Category, validated_data)

    def update(self, instance, validated_data):
        return services.update_catalog_item(instance, validated_data)


class FeatureSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feature
        fields = ("id", "name", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")

    def create(self, validated_data):
        return services.create_catalog_item(Feature, validated_data)

    def update(self, instance, validated_data):
        return services.update_catalog_item(instance, validated_data)


class CarImageReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = CarImage
        fields = ("id", "image", "alt_text", "is_primary", "position")
        read_only_fields = fields


class CarSerializer(serializers.ModelSerializer):
    features = serializers.PrimaryKeyRelatedField(
        queryset=Feature.objects.all(),
        many=True,
        required=False,
    )
    brand_name = serializers.CharField(source="brand.name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    images = CarImageReadSerializer(many=True, read_only=True)
    created_by = serializers.UUIDField(source="created_by_id", read_only=True)

    class Meta:
        model = Car
        fields = (
            "id",
            "slug",
            "brand",
            "brand_name",
            "category",
            "category_name",
            "title",
            "model_year",
            "price",
            "fuel_type",
            "transmission",
            "mileage_km",
            "engine_cc",
            "color",
            "condition",
            "description",
            "features",
            "images",
            "status",
            "is_featured",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "slug",
            "created_by",
            "created_at",
            "updated_at",
        )

    def create(self, validated_data):
        return services.create_car(
            validated_data,
            created_by=self.context["request"].user,
        )

    def update(self, instance, validated_data):
        return services.update_car(instance, validated_data)


class CarImageSerializer(ImageValidationMixin, serializers.ModelSerializer):
    class Meta:
        model = CarImage
        fields = ("id", "image", "alt_text", "is_primary", "position", "created_at")
        read_only_fields = ("id", "created_at")

    def create(self, validated_data):
        return services.create_car_image(
            self.context["car"],
            validated_data,
        )
