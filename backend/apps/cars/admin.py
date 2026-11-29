from django.contrib import admin

from .models import Brand, Car, CarImage, Category, Feature


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Feature)
class FeatureAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


class CarImageInline(admin.TabularInline):
    model = CarImage
    extra = 0


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "brand",
        "category",
        "price",
        "status",
        "model_year",
        "is_featured",
    )
    list_filter = ("status", "brand", "category", "fuel_type", "condition")
    search_fields = ("title", "brand__name", "description")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("features",)
    inlines = (CarImageInline,)
    readonly_fields = ("created_at", "updated_at", "deleted_at")
