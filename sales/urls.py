from django.urls import path
from .views import HomeView, CarDetailView, RegisterView, place_order, order_history
from django.contrib.auth.views import LogoutView
from django.conf import settings
from django.conf.urls.static import static
from .views import LoginView
from .views import profile_view
urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('logout/', LogoutView.as_view(next_page='home'), name='logout'),
    path('car/<int:pk>/', CarDetailView.as_view(), name='car_detail'),
    path('register/', RegisterView.as_view(), name='register'),
    path('order/<int:car_id>/', place_order, name='place_order'),
    path('order-history/', order_history, name='order_history'),
    path('login/', LoginView.as_view(), name='login'),
    path('profile/', profile_view, name='profile'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
