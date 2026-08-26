import uuid
from datetime import datetime

from django.contrib.gis.geos import Point
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.services import AuditLog
from apps.households.models import Household, HouseholdLocation, HouseholdMember
from apps.households.serializers import HouseholdLocationSerializer


def api_root(request):
    return JsonResponse({
        "message": "Hesabu API v1",
        "version": "v1",
        "status": "active",
    })


class SyncView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        device_id = request.data.get("device_id")
        operations = request.data.get("operations") or []
        if not isinstance(operations, list):
            return Response({"status": "error", "code": "INVALID_SYNC_REQUEST", "message": "operations must be a list."}, status=status.HTTP_400_BAD_REQUEST)

        seen_operation_ids = set()
        results = []
        for operation in operations:
            operation_id = operation.get("operation_id")
            if operation_id in seen_operation_ids:
                results.append({
                    "operation_id": operation_id,
                    "status": "ALREADY_SYNCED",
                    "client_uuid": operation.get("client_uuid"),
                    "reason": "duplicate operation_id in request",
                })
                continue
            seen_operation_ids.add(operation_id)
            results.append(self._process_operation(request.user, device_id, operation))

        return Response({"status": "success", "device_id": device_id, "results": results}, status=status.HTTP_200_OK)

    def _process_operation(self, user, device_id, operation):
        operation_id = operation.get("operation_id") or str(uuid.uuid4())
        client_uuid = operation.get("client_uuid")
        action = str(operation.get("action", "")).upper()
        entity = str(operation.get("entity", "")).lower()
        version = operation.get("version")

        if entity not in {"household", "household_member", "location"}:
            return self._result(operation_id, "INVALID", client_uuid, None, None, None, reason="unsupported entity")
        if action not in {"CREATE", "UPDATE"}:
            return self._result(operation_id, "INVALID", client_uuid, None, None, None, reason="unsupported action")
        if not client_uuid:
            return self._result(operation_id, "INVALID", client_uuid, None, None, None, reason="missing client_uuid")

        try:
            if entity == "household":
                return self._sync_household(user, operation_id, client_uuid, action, version, operation.get("data") or {})
            if entity == "household_member":
                return self._sync_household_member(user, operation_id, client_uuid, action, version, operation.get("data") or {})
            return self._sync_location(user, operation_id, client_uuid, action, version, operation.get("data") or {})
        except Exception as exc:  # pragma: no cover - safety net for server-side validation
            return self._result(operation_id, "REJECTED", client_uuid, None, None, None, reason=str(exc))

    def _sync_household(self, user, operation_id, client_uuid, action, version, data):
        if action == "CREATE":
            existing = Household.objects.filter(client_uuid=client_uuid).first()
            if existing:
                return self._result(operation_id, "ALREADY_SYNCED", client_uuid, str(existing.id), existing.version, existing.user_id, reason="existing client_uuid")

            household_code = self._generate_household_code()
            household = Household.objects.create(
                id=uuid.uuid4(),
                household_code=household_code,
                user=user,
                user_id=user.id,
                client_uuid=client_uuid,
                housing_type=data.get("housing_type"),
                tenure=data.get("tenure"),
                income_bracket=data.get("income_bracket"),
                water_access=bool(data.get("water_access", False)),
                electricity_access=bool(data.get("electricity_access", False)),
                internet_access=bool(data.get("internet_access", False)),
                submission_status="submitted",
                synced=True,
                last_synced_at=timezone.now(),
                version=1,
            )
            AuditLog.write("household", "offline_household_synced", {"client_uuid": str(client_uuid), "device_id": user.id}, actor_user_id=user.id, entity_id=household.id)
            return self._result(operation_id, "CREATED", str(client_uuid), str(household.id), household.version, household.user_id)

        household = Household.objects.filter(client_uuid=client_uuid).first()
        if not household:
            return self._result(operation_id, "REJECTED", client_uuid, None, None, None, reason="household not found")
        if household.user_id != user.id:
            return self._result(operation_id, "REJECTED", client_uuid, str(household.id), household.version, household.user_id, reason="ownership mismatch")
        if version is not None and int(version) < int(household.version):
            return self._result(operation_id, "CONFLICT", client_uuid, str(household.id), household.version, household.user_id, client_version=version, resolution_required=True)

        for field in ["housing_type", "tenure", "income_bracket", "water_access", "electricity_access", "internet_access"]:
            if field in data:
                setattr(household, field, data[field])
        household.version = int(household.version or 1) + 1
        household.updated_at = timezone.now()
        household.save(update_fields=["housing_type", "tenure", "income_bracket", "water_access", "electricity_access", "internet_access", "version", "updated_at"])
        return self._result(operation_id, "UPDATED", str(client_uuid), str(household.id), household.version, household.user_id)

    def _sync_household_member(self, user, operation_id, client_uuid, action, version, data):
        household_client_uuid = data.get("household_client_uuid")
        if not household_client_uuid:
            return self._result(operation_id, "REJECTED", client_uuid, None, None, None, reason="missing household_client_uuid")

        household = Household.objects.filter(client_uuid=household_client_uuid).first()
        if not household:
            return self._result(operation_id, "REJECTED", client_uuid, None, None, None, reason="referenced household missing")
        if household.user_id != user.id:
            return self._result(operation_id, "REJECTED", client_uuid, str(household.id), household.version, household.user_id, reason="ownership mismatch")

        if action == "CREATE":
            existing = HouseholdMember.objects.filter(client_uuid=client_uuid).first()
            if existing:
                return self._result(operation_id, "ALREADY_SYNCED", client_uuid, str(existing.id), existing.version, household.id, reason="existing member client_uuid")

            member = HouseholdMember.objects.create(
                id=uuid.uuid4(),
                household=household,
                client_uuid=client_uuid,
                name=data.get("name"),
                relationship_to_head=data.get("relationship_to_head"),
                age=data.get("age"),
                date_of_birth=data.get("date_of_birth"),
                sex=data.get("sex"),
                race=data.get("race"),
                education_level=data.get("education_level"),
                marital_status=data.get("marital_status"),
                language=data.get("language"),
                employment_status=data.get("employment_status"),
                occupation=data.get("occupation"),
                version=1,
            )
            return self._result(operation_id, "CREATED", str(client_uuid), str(member.id), member.version, household.id)

        member = HouseholdMember.objects.filter(client_uuid=client_uuid).first()
        if not member:
            return self._result(operation_id, "REJECTED", client_uuid, None, None, None, reason="member not found")
        if version is not None and int(version) < int(member.version):
            return self._result(operation_id, "CONFLICT", client_uuid, str(member.id), member.version, household.id, client_version=version, resolution_required=True)

        for field in ["name", "relationship_to_head", "age", "date_of_birth", "race", "education_level", "marital_status", "language", "employment_status", "occupation", "sex"]:
            if field in data:
                setattr(member, field, data[field])
        member.version = int(member.version or 1) + 1
        member.updated_at = timezone.now()
        member.save(update_fields=["name", "relationship_to_head", "age", "date_of_birth", "race", "education_level", "marital_status", "language", "employment_status", "occupation", "sex", "version", "updated_at"])
        return self._result(operation_id, "UPDATED", str(client_uuid), str(member.id), member.version, household.id)

    def _sync_location(self, user, operation_id, client_uuid, action, version, data):
        household_client_uuid = data.get("household_client_uuid")
        if not household_client_uuid:
            return self._result(operation_id, "REJECTED", client_uuid, None, None, None, reason="missing household_client_uuid")

        household = Household.objects.filter(client_uuid=household_client_uuid).first()
        if not household:
            return self._result(operation_id, "REJECTED", client_uuid, None, None, None, reason="household not found for location sync")
        if household.user_id != user.id:
            return self._result(operation_id, "REJECTED", client_uuid, str(household.id), household.version, household.user_id, reason="ownership mismatch")

        serializer = HouseholdLocationSerializer(data=data)
        if not serializer.is_valid():
            return self._result(operation_id, "INVALID", client_uuid, str(household.id), household.version, household.user_id, reason=serializer.errors)

        validated = serializer.validated_data
        location = HouseholdLocation.objects.filter(household_id=household.id).first()
        if action == "CREATE":
            if location:
                return self._result(operation_id, "ALREADY_SYNCED", client_uuid, str(location.id), getattr(location, "version", 1), household.id, reason="location already exists")
            with transaction.atomic():
                location = HouseholdLocation.objects.create(
                    id=uuid.uuid4(),
                    household=household,
                    client_uuid=client_uuid,
                    latitude=validated["latitude"],
                    longitude=validated["longitude"],
                    geometry=Point(float(validated["longitude"]), float(validated["latitude"]), srid=4326),
                    gps_accuracy_m=validated["accuracy"],
                    gps_accuracy_status=validated["accuracy_status"],
                    captured_at=validated["captured_at"],
                    source=validated["source"],
                    validation_status="accepted",
                    version=1,
                )
            return self._result(operation_id, "CREATED", str(client_uuid), str(location.id), getattr(location, "version", 1), household.id)

        if not location:
            return self._result(operation_id, "REJECTED", client_uuid, None, None, None, reason="location not found")
        if version is not None and int(version) < int(getattr(location, "version", 1)):
            return self._result(operation_id, "CONFLICT", client_uuid, str(location.id), getattr(location, "version", 1), household.id, client_version=version, resolution_required=True)

        location.latitude = validated["latitude"]
        location.longitude = validated["longitude"]
        location.geometry = Point(float(validated["longitude"]), float(validated["latitude"]), srid=4326)
        location.gps_accuracy_m = validated["accuracy"]
        location.gps_accuracy_status = validated["accuracy_status"]
        location.captured_at = validated["captured_at"]
        location.source = validated["source"]
        location.validation_status = "accepted"
        location.version = int(getattr(location, "version", 1)) + 1
        location.updated_at = timezone.now()
        location.save(update_fields=["latitude", "longitude", "geometry", "gps_accuracy_m", "gps_accuracy_status", "captured_at", "source", "validation_status", "version", "updated_at"])
        return self._result(operation_id, "UPDATED", str(client_uuid), str(location.id), location.version, household.id)

    @staticmethod
    def _generate_household_code():
        from django.db import connection

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT nextval('household_code_seq')")
                seq = cursor.fetchone()[0]
            return f"HH-{datetime.now().year}-{seq:06d}"
        except Exception:
            fallback = uuid.uuid4().hex[:6].upper()
            return f"HH-{datetime.now().year}-{fallback}"

    @staticmethod
    def _result(operation_id, status, client_uuid, server_id, server_version, owner_id, **extra):
        payload = {
            "operation_id": operation_id,
            "status": status,
            "client_uuid": client_uuid,
            "server_id": server_id,
            "server_version": server_version,
            "owner_id": owner_id,
        }
        payload.update(extra)
        return payload
