import csv
import json
from datetime import timedelta

from django.db import connection
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User
from apps.accounts.authentication import DashboardDemoAuthentication, FirebaseAuthentication, PhoneJWTAuthentication
from apps.api.dashboard_permissions import IsDashboardAdministrator
from apps.api.dashboard_serializers import DashboardDevLoginSerializer, DashboardHouseholdSerializer
from apps.households.models import Household, HouseholdLocation, HouseholdMember


class DashboardBaseView(APIView):
    authentication_classes = [DashboardDemoAuthentication, FirebaseAuthentication, PhoneJWTAuthentication]
    permission_classes = [IsAuthenticated, IsDashboardAdministrator]

    def get_permissions(self):
        if settings.DEBUG and settings.DASHBOARD_DEV_AUTH:
            return [AllowAny()]
        return [permission() for permission in self.permission_classes]


class DashboardDevLoginView(APIView):
    """Development-only session bridge; never enabled by production settings."""

    permission_classes = [AllowAny]

    @extend_schema(request=DashboardDevLoginSerializer, summary="Development-only dashboard login")
    def post(self, request):
        if not settings.DEBUG or not settings.DASHBOARD_DEV_AUTH:
            return Response({"status": "error", "code": "DEV_AUTH_DISABLED", "message": "Development dashboard authentication is disabled."}, status=status.HTTP_404_NOT_FOUND)
        serializer = DashboardDevLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        admin = User.objects.filter(role="admin", deleted_at__isnull=True).order_by("created_at").first()
        if not admin:
            return Response({"status": "error", "code": "NO_ADMIN_ACCOUNT", "message": "No existing administrator account is available for development authentication."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        refresh = RefreshToken.for_user(admin)
        return Response({"status":"success","data":{"access":str(refresh.access_token),"refresh":str(refresh),"user":{"id":str(admin.id),"phone":admin.phone,"role":"admin"},"mode":"development","display_name":serializer.validated_data["name"],"email":serializer.validated_data["email"]}})


def _parse_date(value, name):
    if not value:
        return None
    try:
        return timezone.datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError({name: "Use YYYY-MM-DD."}) from exc


def _household_queryset(request):
    qs = Household.objects.filter(deleted_at__isnull=True).annotate(member_count=Count("members", filter=Q(members__deleted_at__isnull=True)))
    search = request.query_params.get("search")
    if search:
        qs = qs.filter(household_code__icontains=search[:100])
    status_value = request.query_params.get("status")
    if status_value:
        if len(status_value) > 32:
            raise ValidationError({"status": "Status is too long."})
        qs = qs.filter(submission_status=status_value)
    start = _parse_date(request.query_params.get("date_from"), "date_from")
    end = _parse_date(request.query_params.get("date_to"), "date_to")
    if start:
        qs = qs.filter(created_at__date__gte=start)
    if end:
        qs = qs.filter(created_at__date__lte=end)
    ordering = request.query_params.get("ordering", "-created_at")
    allowed = {"created_at", "-created_at", "updated_at", "-updated_at", "submitted_at", "-submitted_at", "household_code", "-household_code", "submission_status", "-submission_status"}
    if ordering not in allowed:
        raise ValidationError({"ordering": "Unsupported ordering field."})
    return qs.order_by(ordering)


class DashboardOverviewView(DashboardBaseView):
    @extend_schema(summary="Dashboard aggregate overview", responses={200: OpenApiResponse(description="Supported dashboard aggregates")})
    def get(self, request):
        qs = Household.objects.filter(deleted_at__isnull=True)
        today = timezone.localdate()
        member_qs = HouseholdMember.objects.filter(deleted_at__isnull=True, household__deleted_at__isnull=True)
        submitted = qs.filter(submission_status__in=["submitted", "validated", "synced"])
        trend = submitted.filter(submitted_at__date__gte=today - timedelta(days=29)).annotate(day=TruncDate("submitted_at")).values("day").annotate(value=Count("id")).order_by("day")
        active_cutoff = timezone.now() - timedelta(days=1)
        return Response({"status": "success", "data": {
            "total_households": qs.count(), "total_members": member_qs.count(),
            "completed_households": submitted.count(), "draft_households": qs.filter(submission_status="draft").count(),
            "submissions_today": submitted.filter(submitted_at__date=today).count(),
            "submissions_over_time": list(trend), "active_users_24h": User.objects.filter(deleted_at__isnull=True, last_login_at__gte=active_cutoff).count(),
            "synchronization": {"synced_households": qs.filter(synced=True).count(), "pending_households": qs.filter(synced=False).count()},
            "unsupported": ["county/sub_county/ward aggregates", "population sex/age distributions require member aggregation endpoint", "sync_queue failure metrics depend on optional SQL table"],
        }})


class DashboardHouseholdListView(generics.ListAPIView):
    authentication_classes = [DashboardDemoAuthentication, FirebaseAuthentication, PhoneJWTAuthentication]
    permission_classes = [IsAuthenticated, IsDashboardAdministrator]
    def get_permissions(self):
        if settings.DEBUG and settings.DASHBOARD_DEV_AUTH:
            return [AllowAny()]
        return [permission() for permission in self.permission_classes]

    serializer_class = DashboardHouseholdSerializer
    class Pagination(PageNumberPagination):
        page_size = 50
        page_size_query_param = "page_size"
        max_page_size = 200

    pagination_class = Pagination

    def get_queryset(self):
        return _household_queryset(self.request).only("id", "household_code", "user_id", "housing_type", "tenure", "submission_status", "gps_accuracy_m", "synced", "last_synced_at", "submitted_at", "created_at", "updated_at")


class DashboardPopulationView(DashboardBaseView):
    @extend_schema(summary="Population aggregates from household members")
    def get(self, request):
        members = HouseholdMember.objects.filter(deleted_at__isnull=True, household__deleted_at__isnull=True)
        by_sex = list(members.values("sex").annotate(count=Count("id")).order_by("sex"))
        by_age = []
        for low, high, label in [(0, 4, "0-4"), (5, 14, "5-14"), (15, 24, "15-24"), (25, 44, "25-44"), (45, 64, "45-64"), (65, 200, "65+")]:
            by_age.append({"group": label, "count": members.filter(age__gte=low, age__lte=high).count()})
        sizes = Household.objects.filter(deleted_at__isnull=True).annotate(size=Count("members", filter=Q(members__deleted_at__isnull=True))).values("size").annotate(count=Count("id")).order_by("size")
        average = members.count() / max(Household.objects.filter(deleted_at__isnull=True).count(), 1)
        return Response({"status":"success","data":{"total_population":members.count(),"population_by_sex":by_sex,"population_by_age_group":by_age,"household_size_distribution":list(sizes),"average_household_size":round(average,2)}})


class DashboardGeographyView(DashboardBaseView):
    @extend_schema(summary="Paginated household points as GeoJSON", parameters=[OpenApiParameter("bbox", str, description="minLon,minLat,maxLon,maxLat")])
    def get(self, request):
        bbox = request.query_params.get("bbox")
        try:
            limit = min(int(request.query_params.get("limit", "500")), 5000)
            if limit < 1:
                raise ValueError
        except ValueError as exc:
            raise ValidationError({"limit": "Use a positive integer up to 5000."}) from exc
        params = []
        where = ["h.deleted_at IS NULL"]
        if bbox:
            try:
                values = [float(v) for v in bbox.split(",")]
                if len(values) != 4 or values[0] >= values[2] or values[1] >= values[3]: raise ValueError
            except ValueError as exc:
                raise ValidationError({"bbox":"Use minLon,minLat,maxLon,maxLat."}) from exc
            where.append("ST_Intersects(l.geometry, ST_MakeEnvelope(%s,%s,%s,%s,4326))")
            params.extend(values)
        sql = f"SELECT h.id,h.household_code,h.submission_status,l.latitude,l.longitude,l.gps_accuracy_m,l.captured_at,ST_AsGeoJSON(l.geometry) FROM households h JOIN household_locations l ON l.household_id=h.id WHERE {' AND '.join(where)} ORDER BY l.captured_at DESC LIMIT %s"
        params.append(limit)
        with connection.cursor() as cursor:
            cursor.execute(sql, params); rows=cursor.fetchall()
        features=[{"type":"Feature","geometry":json.loads(row[7]),"properties":{"household_id":str(row[0]),"household_code":row[1],"submission_status":row[2],"latitude":row[3],"longitude":row[4],"gps_accuracy_m":float(row[5]),"captured_at":row[6]}} for row in rows]
        return Response({"type":"FeatureCollection","features":features,"meta":{"returned":len(features),"limit":limit,"hierarchy_supported":False}})


class DashboardQualityView(DashboardBaseView):
    def get(self, request):
        qs=Household.objects.filter(deleted_at__isnull=True); members=HouseholdMember.objects.filter(deleted_at__isnull=True,household__deleted_at__isnull=True)
        result={"total_records":qs.count(),"incomplete_households":qs.filter(Q(tenure__isnull=True)|Q(income_bracket__isnull=True)).count(),"missing_gps":qs.filter(Q(geom__isnull=True)|Q(gps_accuracy_m__isnull=True)).count(),"poor_gps_accuracy":qs.filter(gps_accuracy_m__gt=15).count(),"incomplete_members":members.filter(Q(name__isnull=True)|Q(age__isnull=True)|Q(relationship_to_head__isnull=True)|Q(education_level__isnull=True)|Q(employment_status__isnull=True)).values("household_id").distinct().count(),"potential_duplicates":"not available from current ORM fields"}
        return Response({"status":"success","data":result})


class DashboardActivityView(DashboardBaseView):
    def get(self, request):
        cutoff=timezone.now()-timedelta(days=1); users=User.objects.filter(deleted_at__isnull=True)
        return Response({"status":"success","data":{"registered_users":users.count(),"active_users_24h":users.filter(last_login_at__gte=cutoff).count(),"users_with_submissions":Household.objects.filter(deleted_at__isnull=True).values("user_id").distinct().count()}})


class DashboardSyncView(DashboardBaseView):
    def get(self, request):
        qs=Household.objects.filter(deleted_at__isnull=True); data={"synced_households":qs.filter(synced=True).count(),"pending_households":qs.filter(synced=False).count(),"last_synchronization":qs.order_by("-last_synced_at").values_list("last_synced_at",flat=True).first(),"sync_queue":"not exposed because no Django model is defined for sync_queue"}
        return Response({"status":"success","data":data})


def _export_response(rows, filename, fields):
    response=HttpResponse(content_type="text/csv"); response["Content-Disposition"]=f'attachment; filename="{filename}"'; writer=csv.writer(response); writer.writerow(fields); writer.writerows(rows); return response


class DashboardHouseholdExportView(DashboardBaseView):
    def get(self, request):
        qs=_household_queryset(request).values_list("id","household_code","user_id","submission_status","created_at","updated_at","synced")[:100000]
        return _export_response(qs,"hesabu-households.csv",["id","household_code","user_id","submission_status","created_at","updated_at","synced"])


class DashboardPopulationExportView(DashboardBaseView):
    def get(self, request):
        rows=HouseholdMember.objects.filter(deleted_at__isnull=True).values_list("id","household_id","age","sex","relationship_to_head","created_at")[:100000]
        return _export_response(rows,"hesabu-population.csv",["id","household_id","age","sex","relationship_to_head","created_at"])
