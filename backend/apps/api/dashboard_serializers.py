from rest_framework import serializers


class DashboardDevLoginSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=1, max_length=120, trim_whitespace=True)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(min_length=1, write_only=True)


class DashboardHouseholdSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    household_code = serializers.CharField()
    user_id = serializers.UUIDField()
    housing_type = serializers.CharField(allow_null=True)
    tenure = serializers.CharField(allow_null=True)
    submission_status = serializers.CharField()
    gps_accuracy_m = serializers.DecimalField(max_digits=6, decimal_places=2, allow_null=True)
    synced = serializers.BooleanField()
    last_synced_at = serializers.DateTimeField(allow_null=True)
    submitted_at = serializers.DateTimeField(allow_null=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    member_count = serializers.IntegerField()


class GeoJSONFeatureSerializer(serializers.Serializer):
    type = serializers.CharField()
    geometry = serializers.JSONField(allow_null=True)
    properties = serializers.JSONField()
