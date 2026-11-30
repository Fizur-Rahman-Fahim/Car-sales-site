from datetime import date

from django.utils import timezone
from rest_framework import serializers

from . import services
from .models import TestDriveRequest, WishlistItem


class WishlistCreateSerializer(serializers.Serializer):
    car_id = serializers.UUIDField()


class WishlistItemSerializer(serializers.ModelSerializer):
    car_id = serializers.UUIDField(read_only=True)
    car_slug = serializers.CharField(source="car.slug", read_only=True)
    car_title = serializers.CharField(source="car.title", read_only=True)
    car_brand = serializers.CharField(source="car.brand.name", read_only=True)
    car_price = serializers.DecimalField(
        source="car.price",
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )
    car_status = serializers.CharField(source="car.status", read_only=True)
    car_image = serializers.SerializerMethodField()

    class Meta:
        model = WishlistItem
        fields = (
            "id",
            "car_id",
            "car_slug",
            "car_title",
            "car_brand",
            "car_price",
            "car_status",
            "car_image",
            "created_at",
        )
        read_only_fields = fields

    def get_car_image(self, obj) -> str:
        images = list(obj.car.images.all())
        image = next((item for item in images if item.is_primary), None)
        if image is None:
            image = images[0] if images else None
        return image.image.url if image else ""


class TestDriveCreateSerializer(serializers.Serializer):
    car_id = serializers.UUIDField()
    preferred_date = serializers.DateField()
    preferred_time_slot = serializers.CharField(max_length=50)
    phone = serializers.RegexField(
        regex=r"^(01\d{9}|\+8801\d{9})$",
        max_length=20,
    )
    message = serializers.CharField(max_length=1000, required=False, allow_blank=True)

    def validate_preferred_date(self, value: date) -> date:
        if value <= timezone.localdate():
            raise serializers.ValidationError(
                "Choose a future date for the test drive."
            )
        return value

    def create(self, validated_data):
        return services.create_test_drive_request(
            self.context["request"].user,
            **validated_data,
        )


class TestDriveRequestSerializer(serializers.ModelSerializer):
    car_slug = serializers.CharField(source="car.slug", read_only=True)
    car_title = serializers.CharField(source="car.title", read_only=True)
    car_brand = serializers.CharField(source="car.brand.name", read_only=True)

    class Meta:
        model = TestDriveRequest
        fields = (
            "id",
            "car",
            "car_slug",
            "car_title",
            "car_brand",
            "preferred_date",
            "preferred_time_slot",
            "phone",
            "message",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class TestDriveStaffRequestSerializer(TestDriveRequestSerializer):
    class Meta(TestDriveRequestSerializer.Meta):
        fields = TestDriveRequestSerializer.Meta.fields + ("admin_note",)
        read_only_fields = fields


class TestDriveCustomerUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(TestDriveRequest.Status.CANCELLED,),
    )

    def validate(self, attrs):
        if "status" not in attrs:
            raise serializers.ValidationError({"status": "This field is required."})
        return attrs

    def update(self, instance, validated_data):
        return services.update_test_drive_request(
            instance.pk,
            self.context["request"].user,
            status=validated_data["status"],
        )


class TestDriveStaffUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(
            TestDriveRequest.Status.APPROVED,
            TestDriveRequest.Status.REJECTED,
            TestDriveRequest.Status.COMPLETED,
        ),
    )
    admin_note = serializers.CharField(
        max_length=1000, required=False, allow_blank=True
    )

    def validate(self, attrs):
        if "status" not in attrs:
            raise serializers.ValidationError({"status": "This field is required."})
        return attrs

    def update(self, instance, validated_data):
        return services.update_test_drive_request(
            instance.pk,
            self.context["request"].user,
            status=validated_data["status"],
            admin_note=validated_data.get("admin_note"),
        )


class TestDriveListFilterSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=TestDriveRequest.Status.choices,
        required=False,
    )
