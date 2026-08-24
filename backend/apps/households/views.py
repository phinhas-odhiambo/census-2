import uuid
from datetime import datetime

from django.db import transaction
import math

from django.conf import settings
from django.contrib.gis.geos import Point
from django.db import connection
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.services import AuditLog
from apps.households.models import Household, HouseholdMember
from apps.households.permissions import IsHouseholdOwner
from apps.households.serializers import HouseholdLocationSerializer, HouseholdMemberSerializer, HouseholdSerializer


class HouseholdListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        households = Household.objects.filter(user_id=request.user.id).order_by("-created_at")
        serializer = HouseholdSerializer(households, many=True)
        return Response({"status": "success", "data": serializer.data}, status=status.HTTP_200_OK)

    def post(self, request, *args, **kwargs):
        serializer = HouseholdSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"status": "error", "code": "INVALID_HOUSEHOLD", "message": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        household = Household(
            id=uuid.uuid4(),
            household_code="",
            user=request.user,
            housing_type=serializer.validated_data.get("housing_type"),
            tenure=serializer.validated_data.get("tenure"),
            income_bracket=serializer.validated_data.get("income_bracket"),
            water_access=serializer.validated_data.get("water_access", False),
            electricity_access=serializer.validated_data.get("electricity_access", False),
            internet_access=serializer.validated_data.get("internet_access", False),
            submission_status="draft",
        )
        household.household_code = self._generate_household_code()
        household.save(force_insert=True)
        # Use the existing audit system when available.
        try:
            from apps.accounts.services import AuditLog
            AuditLog.write("household", "household_created", {"household_id": str(household.id)}, actor_user_id=request.user.id, entity_id=str(household.id))
        except Exception:
            pass
        return Response({"status": "success", "data": HouseholdSerializer(household).data}, status=status.HTTP_201_CREATED)

    @staticmethod
    def _generate_household_code():
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute("SELECT nextval('household_code_seq')")
            seq = cursor.fetchone()[0]
        year = datetime.now().year
        return f"HH-{year}-{seq:06d}"


class HouseholdDetailView(APIView):
    permission_classes = [IsAuthenticated, IsHouseholdOwner]

    def get_object(self, request, id):
        household = get_object_or_404(Household, id=id)
        self.check_object_permissions(request, household)
        return household

    def get(self, request, *args, **kwargs):
        household = self.get_object(request, kwargs["id"])
        return Response({"status": "success", "data": HouseholdSerializer(household).data}, status=status.HTTP_200_OK)

    def patch(self, request, *args, **kwargs):
        household = self.get_object(request, kwargs["id"])
        if household.submission_status == "submitted":
            return Response({"status": "error", "code": "HOUSEHOLD_LOCKED", "message": "Submitted households cannot be modified."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = HouseholdSerializer(household, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response({"status": "error", "code": "INVALID_HOUSEHOLD", "message": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        try:
            from apps.accounts.services import AuditLog
            AuditLog.write("household", "household_updated", {"household_id": str(household.id)}, actor_user_id=request.user.id, entity_id=str(household.id))
        except Exception:
            pass
        return Response({"status": "success", "data": HouseholdSerializer(household).data}, status=status.HTTP_200_OK)


class HouseholdSubmitView(APIView):
    permission_classes = [IsAuthenticated, IsHouseholdOwner]

    def post(self, request, *args, **kwargs):
        household = get_object_or_404(Household, id=kwargs["id"])
        self.check_object_permissions(request, household)
        if household.submission_status == "submitted":
            return Response({"status": "error", "code": "ALREADY_SUBMITTED", "message": "Household already submitted."}, status=status.HTTP_400_BAD_REQUEST)
        household.submission_status = "submitted"
        household.submitted_at = __import__("django.utils.timezone").utils.timezone.now()
        household.save(update_fields=["submission_status", "submitted_at", "updated_at"])
        try:
            from apps.accounts.services import AuditLog
            AuditLog.write("household", "household_submitted", {"household_id": str(household.id)}, actor_user_id=request.user.id, entity_id=str(household.id))
        except Exception:
            pass
        return Response({"status": "success", "data": HouseholdSerializer(household).data}, status=status.HTTP_200_OK)


class HouseholdMemberListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsHouseholdOwner]

    def get_object(self, request, household_id):
        household = get_object_or_404(Household, id=household_id)
        self.check_object_permissions(request, household)
        return household

    def get(self, request, *args, **kwargs):
        household = self.get_object(request, kwargs["id"])
        members = HouseholdMember.objects.filter(household_id=household.id).order_by("created_at")
        return Response({"status": "success", "data": HouseholdMemberSerializer(members, many=True).data}, status=status.HTTP_200_OK)

    def post(self, request, *args, **kwargs):
        household = self.get_object(request, kwargs["id"])
        if household.submission_status == "submitted":
            return Response({"status": "error", "code": "HOUSEHOLD_LOCKED", "message": "Submitted households cannot be modified."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = HouseholdMemberSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"status": "error", "code": "INVALID_MEMBER", "message": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        member = serializer.save(household=household)
        try:
            from apps.accounts.services import AuditLog
            AuditLog.write("household_member", "member_created", {"household_id": str(household.id), "member_id": str(member.id)}, actor_user_id=request.user.id, entity_id=str(member.id))
        except Exception:
            pass
        return Response({"status": "success", "data": HouseholdMemberSerializer(member).data}, status=status.HTTP_201_CREATED)


class HouseholdMemberDetailView(APIView):
    permission_classes = [IsAuthenticated, IsHouseholdOwner]

    def get_object(self, request, household_id, member_id):
        household = get_object_or_404(Household, id=household_id)
        self.check_object_permissions(request, household)
        member = get_object_or_404(HouseholdMember, id=member_id, household_id=household.id)
        return household, member

    def get(self, request, *args, **kwargs):
        household, member = self.get_object(request, kwargs["id"], kwargs["member_id"])
        return Response({"status": "success", "data": HouseholdMemberSerializer(member).data}, status=status.HTTP_200_OK)

    def patch(self, request, *args, **kwargs):
        household, member = self.get_object(request, kwargs["id"], kwargs["member_id"])
        if household.submission_status == "submitted":
            return Response({"status": "error", "code": "HOUSEHOLD_LOCKED", "message": "Submitted households cannot be modified."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = HouseholdMemberSerializer(member, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response({"status": "error", "code": "INVALID_MEMBER", "message": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        try:
            from apps.accounts.services import AuditLog
            AuditLog.write("household_member", "member_updated", {"household_id": str(household.id), "member_id": str(member.id)}, actor_user_id=request.user.id, entity_id=str(member.id))
        except Exception:
            pass
        return Response({"status": "success", "data": HouseholdMemberSerializer(member).data}, status=status.HTTP_200_OK)


class HouseholdLocationView(APIView):
    permission_classes = [IsAuthenticated, IsHouseholdOwner]

    def get_object(self, request, household_id):
        household = get_object_or_404(Household, id=household_id)
        self.check_object_permissions(request, household)
        return household

    def _build_point(self, latitude, longitude):
        point = Point(float(longitude), float(latitude), srid=4326)
        if not math.isfinite(point.x) or not math.isfinite(point.y):
            raise ValueError("GPS coordinates must be finite numbers.")
        return point

    def _validate_enumeration_area(self, point):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM enumeration_areas ea WHERE ST_Within(ST_GeomFromEWKT(%s), ea.geom)) THEN 'INSIDE'
                    WHEN EXISTS (SELECT 1 FROM enumeration_areas ea WHERE ST_DWithin(ST_GeomFromEWKT(%s), ea.geom, %s)) THEN 'BOUNDARY'
                    WHEN EXISTS (SELECT 1 FROM enumeration_areas ea) THEN 'OUTSIDE'
                    ELSE 'UNKNOWN'
                END
                """,
                [point.ewkt, point.ewkt, settings.GPS_BOUNDARY_TOLERANCE_METERS],
            )
            result = cursor.fetchone()
        return result[0] if result else "UNKNOWN"

    def _detect_duplicate_location(self, household, point):
        threshold = getattr(settings, "GPS_DUPLICATE_DISTANCE_METERS", 5.0)
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM household_locations l
                        JOIN enumeration_areas ea ON ST_Intersects(l.geometry, ea.geom)
                        WHERE l.household_id <> %s
                          AND ST_DWithin(l.geometry, ST_GeomFromEWKT(%s), %s)
                          AND ST_Intersects(ST_GeomFromEWKT(%s), ea.geom)
                    ) THEN 'DUPLICATE_CANDIDATE'
                    ELSE 'CLEAR'
                END
                """,
                [str(household.id), point.ewkt, threshold, point.ewkt],
            )
            result = cursor.fetchone()
        return result[0] if result else "CLEAR"

    def _build_geojson(self, household_id, latitude, longitude, gps_status, accuracy, source, enum_status, duplicate_status, captured_at):
        return {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(longitude), float(latitude)]},
            "properties": {
                "household_id": str(household_id),
                "gps_status": gps_status,
                "accuracy": float(accuracy),
                "source": source,
                "captured_at": captured_at.isoformat().replace("+00:00", "Z") if hasattr(captured_at, "isoformat") else captured_at,
                "enumeration_area_status": enum_status,
                "duplicate_status": duplicate_status,
            },
        }

    @extend_schema(summary="Submit household GPS location", description="Capture household GPS point, validate accuracy, and return GeoJSON geometry.")
    def post(self, request, *args, **kwargs):
        household = self.get_object(request, kwargs["id"])
        serializer = HouseholdLocationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"status": "error", "code": "INVALID_LOCATION", "message": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        validated = serializer.validated_data
        latitude = float(validated["latitude"])
        longitude = float(validated["longitude"])
        accuracy = float(validated["accuracy"])
        accuracy_status = validated["accuracy_status"]
        source = validated["source"]
        captured_at = validated["captured_at"]
        point = self._build_point(latitude, longitude)
        enum_status = self._validate_enumeration_area(point)
        duplicate_status = self._detect_duplicate_location(household, point)

        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO household_locations (household_id, latitude, longitude, geometry, gps_accuracy_m, gps_accuracy_status, captured_at, source, validation_status)
                VALUES (%s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s, %s, %s, %s, 'accepted')
                ON CONFLICT (household_id)
                DO UPDATE SET
                    latitude = EXCLUDED.latitude,
                    longitude = EXCLUDED.longitude,
                    geometry = EXCLUDED.geometry,
                    gps_accuracy_m = EXCLUDED.gps_accuracy_m,
                    gps_accuracy_status = EXCLUDED.gps_accuracy_status,
                    captured_at = EXCLUDED.captured_at,
                    source = EXCLUDED.source,
                    validation_status = EXCLUDED.validation_status,
                    updated_at = NOW()
                """,
                [str(household.id), latitude, longitude, longitude, latitude, accuracy, accuracy_status, captured_at, source],
            )
            cursor.execute(
                """
                UPDATE households
                SET geom = ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                    gps_accuracy_m = %s,
                    location_validation_status = 'accepted',
                    updated_at = NOW()
                WHERE id = %s
                """,
                [longitude, latitude, accuracy, str(household.id)],
            )

        gps_status = accuracy_status
        feature = self._build_geojson(household.id, latitude, longitude, gps_status, accuracy, source, enum_status, duplicate_status, captured_at)

        data = {
            "household_id": str(household.id),
            "gps_status": gps_status,
            "accuracy_status": accuracy_status,
            "accuracy": float(accuracy),
            "source": source,
            "captured_at": captured_at.isoformat().replace("+00:00", "Z") if hasattr(captured_at, "isoformat") else captured_at,
            "geometry": feature["geometry"],
            "enumeration_area_status": enum_status,
            "duplicate_status": duplicate_status,
        }

        details = {
            "household_id": str(household.id),
            "gps_status": gps_status,
            "source": source,
            "accuracy": accuracy,
            "enumeration_area_status": enum_status,
            "duplicate_status": duplicate_status,
        }
        AuditLog.write("household_location", "location_captured", details, actor_user_id=request.user.id, entity_id=household.id)

        return Response({"status": "success", "data": data}, status=status.HTTP_200_OK)
