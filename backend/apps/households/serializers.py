import math
from datetime import date

from rest_framework import serializers

from apps.accounts.models import User
from apps.households.gps import classify_gps_accuracy
from apps.households.models import Household, HouseholdMember


class HouseholdSerializer(serializers.ModelSerializer):
    household_id = serializers.SerializerMethodField()

    class Meta:
        model = Household
        fields = [
            "id",
            "household_id",
            "household_code",
            "user_id",
            "housing_type",
            "tenure",
            "income_bracket",
            "submission_status",
            "water_access",
            "electricity_access",
            "internet_access",
            "submitted_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "household_id", "household_code", "user_id", "submission_status", "submitted_at", "created_at", "updated_at"]

    def get_household_id(self, obj):
        return obj.household_code

    def validate_housing_type(self, value):
        valid = {"permanent", "semi_permanent", "temporary", "other"}
        if value is not None and value not in valid:
            raise serializers.ValidationError("Invalid housing type.")
        return value

    def validate_tenure(self, value):
        valid = {"owned", "rented", "occupied_free", "other"}
        if value is not None and value not in valid:
            raise serializers.ValidationError("Invalid tenure value.")
        return value

    def validate_number_of_members(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("number_of_members must be greater than zero.")
        return value

    def validate(self, attrs):
        if "housing_type" in attrs and attrs["housing_type"] is not None and attrs["housing_type"] not in {"permanent", "semi_permanent", "temporary", "other"}:
            raise serializers.ValidationError({"housing_type": "Invalid housing type."})
        if "tenure" in attrs and attrs["tenure"] is not None and attrs["tenure"] not in {"owned", "rented", "occupied_free", "other"}:
            raise serializers.ValidationError({"tenure": "Invalid tenure value."})
        return attrs


class HouseholdMemberSerializer(serializers.ModelSerializer):
    household_id = serializers.SerializerMethodField()

    class Meta:
        model = HouseholdMember
        fields = [
            "id",
            "household_id",
            "name",
            "relationship_to_head",
            "age",
            "date_of_birth",
            "sex",
            "race",
            "education_level",
            "marital_status",
            "language",
            "employment_status",
            "occupation",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "household_id", "created_at", "updated_at"]

    def get_household_id(self, obj):
        return str(obj.household_id)

    def validate_date_of_birth(self, value):
        if value and value > date.today():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        return value

    def validate_relationship_to_head(self, value):
        valid = {"head", "spouse", "child", "son", "daughter", "parent", "sibling", "grandchild", "other_relative", "non_relative"}
        if value is not None and value not in valid:
            raise serializers.ValidationError("Invalid household relationship.")
        return value

    def validate(self, attrs):
        dob = attrs.get("date_of_birth")
        if dob and dob > date.today():
            raise serializers.ValidationError({"date_of_birth": "Date of birth cannot be in the future."})
        return attrs


class HouseholdLocationSerializer(serializers.Serializer):
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()
    accuracy = serializers.FloatField(required=True)
    captured_at = serializers.DateTimeField(required=True)
    source = serializers.CharField(required=True, max_length=32)

    def validate(self, attrs):
        latitude = float(attrs["latitude"])
        longitude = float(attrs["longitude"])
        accuracy = float(attrs["accuracy"])

        if not math.isfinite(latitude):
            raise serializers.ValidationError({"latitude": "Latitude must be a finite number."})
        if not math.isfinite(longitude):
            raise serializers.ValidationError({"longitude": "Longitude must be a finite number."})
        if not (-90 <= latitude <= 90):
            raise serializers.ValidationError({"latitude": "Latitude must be between -90 and 90."})
        if not (-180 <= longitude <= 180):
            raise serializers.ValidationError({"longitude": "Longitude must be between -180 and 180."})
        if not math.isfinite(accuracy) or accuracy <= 0:
            raise serializers.ValidationError({"accuracy": "GPS accuracy must be greater than zero."})
        source = str(attrs["source"]).strip()
        normalized_source = source.upper()
        if normalized_source not in {"GPS", "NETWORK", "MANUAL"}:
            raise serializers.ValidationError({"source": "Location source must be GPS, NETWORK, or MANUAL."})
        attrs["source"] = normalized_source
        attrs["accuracy_status"] = classify_gps_accuracy(accuracy)
        attrs["gps_status"] = attrs["accuracy_status"]
        return attrs
