from rest_framework import serializers


class DashboardInventorySerializer(serializers.Serializer):
    total = serializers.IntegerField()
    available = serializers.IntegerField()
    booked = serializers.IntegerField()
    sold = serializers.IntegerField()
    hidden = serializers.IntegerField()


class DashboardBookingSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    pending_payment = serializers.IntegerField()
    confirmed = serializers.IntegerField()
    completed = serializers.IntegerField()
    cancelled = serializers.IntegerField()
    expired = serializers.IntegerField()


class DashboardUserSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    customer = serializers.IntegerField()
    staff = serializers.IntegerField()
    admin = serializers.IntegerField()


class MonthlyPaidSalesSerializer(serializers.Serializer):
    month = serializers.RegexField(regex=r"^\d{4}-\d{2}$")
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    transactions = serializers.IntegerField()


class DashboardStatsSerializer(serializers.Serializer):
    inventory = DashboardInventorySerializer()
    bookings = DashboardBookingSerializer()
    users = DashboardUserSerializer()
    payments = serializers.DictField(
        child=serializers.DecimalField(
            max_digits=14,
            decimal_places=2,
        )
    )
    monthly_paid_sales = MonthlyPaidSalesSerializer(many=True)
