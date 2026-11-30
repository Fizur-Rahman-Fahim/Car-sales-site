import uuid

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

from . import services
from .models import Profile

User = get_user_model()
MAX_AVATAR_BYTES = 3 * 1024 * 1024
ALLOWED_AVATAR_FORMATS = {"JPEG", "PNG", "WEBP"}


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150)
    phone = serializers.RegexField(
        regex=r"^(01\d{9}|\+8801\d{9})$",
        required=False,
        allow_blank=True,
        max_length=20,
    )
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )
        return normalized

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    def create(self, validated_data):
        return services.register_user(
            **validated_data,
            request=self.context["request"],
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class GoogleLoginSerializer(serializers.Serializer):
    id_token = serializers.CharField(write_only=True)


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField()


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_new_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_new_password(self, value):
        try:
            password_validation.validate_password(value, self.context["request"].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    def validate(self, attrs):
        if not self.context["request"].user.check_password(attrs["current_password"]):
            raise serializers.ValidationError(
                {"current_password": "Current password is incorrect."}
            )
        return attrs


class ProfileSerializer(serializers.ModelSerializer):
    avatar = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Profile
        fields = ("avatar", "avatar_url", "address", "city", "bio")
        read_only_fields = ("avatar_url",)

    def validate_avatar(self, image):
        if image is None:
            return image
        if image.size > MAX_AVATAR_BYTES:
            raise serializers.ValidationError("Avatar image must be 3 MB or smaller.")
        try:
            with Image.open(image) as uploaded:
                image_format = uploaded.format
                if image_format not in ALLOWED_AVATAR_FORMATS:
                    raise serializers.ValidationError(
                        "Avatar must be a JPEG, PNG, or WebP image."
                    )
                uploaded.verify()
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as exc:
            raise serializers.ValidationError("Upload a valid image file.") from exc
        image.seek(0)
        suffix = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}[image_format]
        image.name = f"{uuid.uuid4().hex}{suffix}"
        image.seek(0)
        return image


class UserMeSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer()

    class Meta:
        model = User
        fields = ("id", "email", "full_name", "phone", "role", "is_verified", "profile")
        read_only_fields = ("id", "email", "role", "is_verified")

    def update(self, instance, validated_data):
        return services.update_profile(instance, validated_data)


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "role",
            "is_active",
            "is_verified",
            "date_joined",
        )
        read_only_fields = fields


class AdminUserListFilterSerializer(serializers.Serializer):
    search = serializers.CharField(max_length=150, required=False, allow_blank=True)
    page = serializers.IntegerField(min_value=1, required=False)
    page_size = serializers.IntegerField(min_value=1, max_value=50, required=False)

    def validate(self, attrs):
        unknown_fields = set(self.initial_data) - {"search", "page", "page_size"}
        if unknown_fields:
            raise serializers.ValidationError(
                {field: "Unknown query parameter." for field in unknown_fields}
            )
        return attrs


class AdminUserUpdateSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=User.Role.choices, required=False)
    is_active = serializers.BooleanField(required=False)

    def validate(self, attrs):
        unknown_fields = set(self.initial_data) - {"role", "is_active"}
        if unknown_fields:
            raise serializers.ValidationError(
                {
                    field: "This field cannot be changed here."
                    for field in unknown_fields
                }
            )
        if not attrs:
            raise serializers.ValidationError("Provide a role or active-state change.")
        return attrs
