from rest_framework.routers import DefaultRouter

from .views import BrandViewSet, CarViewSet, CategoryViewSet, FeatureViewSet

router = DefaultRouter()
router.register("cars", CarViewSet, basename="car")
router.register("brands", BrandViewSet, basename="brand")
router.register("categories", CategoryViewSet, basename="category")
router.register("features", FeatureViewSet, basename="feature")

urlpatterns = router.urls
