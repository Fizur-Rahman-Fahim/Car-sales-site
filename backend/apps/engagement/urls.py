from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import TestDriveRequestViewSet, WishlistViewSet

router = DefaultRouter()
router.register("wishlist", WishlistViewSet, basename="wishlist")
router.register("test-drives", TestDriveRequestViewSet, basename="test-drive")

urlpatterns = [
    path("", include(router.urls)),
]
