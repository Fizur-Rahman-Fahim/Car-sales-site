from django.contrib.auth import get_user_model
from django.db.models import Q, QuerySet

User = get_user_model()


def admin_user_queryset(*, search: str = "") -> QuerySet:
    queryset = User.objects.order_by("-date_joined")
    if search:
        queryset = queryset.filter(
            Q(email__icontains=search) | Q(full_name__icontains=search)
        )
    return queryset
