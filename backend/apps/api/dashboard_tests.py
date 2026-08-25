from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import Client, SimpleTestCase
from django.test import override_settings
from rest_framework.test import APIRequestFactory, force_authenticate
from apps.accounts.authentication import DashboardDemoAuthentication

from apps.api.dashboard_views import (
    DashboardActivityView,
    DashboardOverviewView,
    DashboardPopulationView,
    DashboardQualityView,
    DashboardSyncView,
    DashboardHouseholdListView,
    DashboardGeographyView,
    DashboardHouseholdExportView,
    DashboardDevLoginView,
)
from apps.accounts.models import User


class DashboardPermissionTests(SimpleTestCase):
    factory = APIRequestFactory()

    @override_settings(ALLOWED_HOSTS=["testserver"], DASHBOARD_ORIGINS=["https://dashboard.example.vercel.app"])
    def test_allowed_dashboard_preflight_returns_success_with_cors_headers(self):
        response = Client().options(
            "/api/dashboard/overview/",
            HTTP_ORIGIN="https://dashboard.example.vercel.app",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization,content-type",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Access-Control-Allow-Origin"], "https://dashboard.example.vercel.app")
        self.assertEqual(response["Access-Control-Allow-Methods"], "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.assertEqual(response["Access-Control-Allow-Headers"], "Content-Type, Authorization")
        self.assertEqual(response["Vary"], "Origin")

    @override_settings(ALLOWED_HOSTS=["testserver"], DASHBOARD_ORIGINS=["https://dashboard.example.vercel.app"])
    def test_disallowed_dashboard_preflight_has_no_allow_origin_header(self):
        response = Client().options(
            "/api/dashboard/overview/",
            HTTP_ORIGIN="https://other.example.com",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization",
        )
        self.assertNotIn("Access-Control-Allow-Origin", response)

    @override_settings(ALLOWED_HOSTS=["testserver"], DASHBOARD_DEMO_AUTH=True, DASHBOARD_DEMO_TOKEN="test-demo-token")
    def test_client_unauthenticated_dashboard_get_is_rejected(self):
        response = Client().get("/api/dashboard/overview/")
        self.assertEqual(response.status_code, 401)

    @override_settings(ALLOWED_HOSTS=["testserver"], DASHBOARD_DEMO_AUTH=True, DASHBOARD_DEMO_TOKEN="test-demo-token")
    def test_client_valid_demo_token_reaches_dashboard_view(self):
        fake = MagicMock(); fake.filter.return_value = fake; fake.count.return_value = 0; fake.annotate.return_value = fake; fake.values.return_value = fake; fake.order_by.return_value = fake
        with patch("apps.api.dashboard_views.Household.objects", fake), patch("apps.api.dashboard_views.HouseholdMember.objects", fake), patch("apps.api.dashboard_views.User.objects", fake):
            response = Client().get("/api/dashboard/overview/", HTTP_AUTHORIZATION="Bearer test-demo-token")
        self.assertEqual(response.status_code, 200)

    @override_settings(DEBUG=True, DASHBOARD_DEV_AUTH=True)
    def test_development_dashboard_overview_allows_unauthenticated_request(self):
        fake = MagicMock(); fake.filter.return_value = fake; fake.count.return_value = 0; fake.annotate.return_value = fake; fake.values.return_value = fake; fake.order_by.return_value = fake
        with patch("apps.api.dashboard_views.Household.objects", fake), patch("apps.api.dashboard_views.HouseholdMember.objects", fake), patch("apps.api.dashboard_views.User.objects", fake):
            response = DashboardOverviewView.as_view()(self.factory.get("/api/dashboard/overview/"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["data"]["total_households"], 0)

    @override_settings(DEBUG=False, DASHBOARD_DEV_AUTH=True)
    def test_production_dashboard_overview_rejects_unauthenticated_request(self):
        response = DashboardOverviewView.as_view()(self.factory.get("/api/dashboard/overview/"))
        self.assertIn(response.status_code, (401, 403))

    def test_unauthenticated_dashboard_request_is_rejected(self):
        response = DashboardOverviewView.as_view()(self.factory.get("/api/dashboard/overview/"))
        self.assertIn(response.status_code, (401, 403))

    @override_settings(DASHBOARD_DEMO_AUTH=True, DASHBOARD_DEMO_TOKEN="test-demo-token")
    def test_valid_demo_token_authenticates_dashboard_admin(self):
        request = self.factory.get("/api/dashboard/overview/", HTTP_AUTHORIZATION="Bearer test-demo-token")
        user_auth = DashboardDemoAuthentication().authenticate(request)
        self.assertIsNotNone(user_auth)
        self.assertEqual(user_auth[0].role, "admin")

    @override_settings(DASHBOARD_DEMO_AUTH=True, DASHBOARD_DEMO_TOKEN="test-demo-token")
    def test_valid_demo_token_reaches_dashboard_view(self):
        self.assertIs(DashboardOverviewView.authentication_classes[0], DashboardDemoAuthentication)
        fake = MagicMock(); fake.filter.return_value = fake; fake.count.return_value = 0; fake.annotate.return_value = fake; fake.values.return_value = fake; fake.order_by.return_value = fake
        request = self.factory.get("/api/dashboard/overview/", HTTP_AUTHORIZATION="Bearer test-demo-token")
        with patch("apps.api.dashboard_views.Household.objects", fake), patch("apps.api.dashboard_views.HouseholdMember.objects", fake), patch("apps.api.dashboard_views.User.objects", fake):
            response = DashboardOverviewView.as_view()(request)
        self.assertEqual(response.status_code, 200)

    @override_settings(DASHBOARD_DEMO_AUTH=True, DASHBOARD_DEMO_TOKEN="test-demo-token")
    def test_demo_token_is_not_accepted_by_mobile_api(self):
        request = self.factory.get("/api/v1/households/", HTTP_AUTHORIZATION="Bearer test-demo-token")
        self.assertIsNone(DashboardDemoAuthentication().authenticate(request))

    @override_settings(DASHBOARD_DEMO_AUTH=True, DASHBOARD_DEMO_TOKEN="test-demo-token")
    def test_invalid_demo_token_is_rejected(self):
        request = self.factory.get("/api/dashboard/overview/", HTTP_AUTHORIZATION="Bearer wrong-token")
        self.assertIsNone(DashboardDemoAuthentication().authenticate(request))

    def test_enumerator_is_rejected(self):
        request = self.factory.get("/api/dashboard/overview/")
        force_authenticate(request, user=User(phone="+254700000001", role="enumerator"))
        response = DashboardOverviewView.as_view()(request)
        self.assertEqual(response.status_code, 403)

    def test_admin_is_allowed_to_reach_view(self):
        request = self.factory.get("/api/dashboard/overview/")
        force_authenticate(request, user=User(phone="+254700000002", role="admin"))
        fake = MagicMock()
        fake.filter.return_value = fake
        fake.count.return_value = 0
        fake.annotate.return_value = fake
        fake.values.return_value = fake
        fake.order_by.return_value = fake
        with patch("apps.api.dashboard_views.Household.objects", fake), patch("apps.api.dashboard_views.HouseholdMember.objects", fake), patch("apps.api.dashboard_views.User.objects", fake):
            response = DashboardOverviewView.as_view()(request)
        self.assertEqual(response.status_code, 200)


class DashboardContractTests(SimpleTestCase):
    factory = APIRequestFactory()

    def setUp(self):
        self.admin = User(phone="+254700000003", role="admin")

    def test_overview_returns_supported_aggregate_keys_and_unsupported_metadata(self):
        request = self.factory.get("/api/dashboard/overview/")
        force_authenticate(request, user=self.admin)
        fake = MagicMock(); fake.filter.return_value = fake; fake.count.return_value = 4; fake.annotate.return_value = fake; fake.values.return_value = fake; fake.order_by.return_value = fake
        with patch("apps.api.dashboard_views.Household.objects", fake), patch("apps.api.dashboard_views.HouseholdMember.objects", fake), patch("apps.api.dashboard_views.User.objects", fake):
            payload = DashboardOverviewView.as_view()(request).data["data"]
        self.assertIn("total_households", payload)
        self.assertIn("submissions_over_time", payload)
        self.assertIn("unsupported", payload)

    def test_population_response_uses_member_dimensions(self):
        request = self.factory.get("/api/dashboard/population/"); force_authenticate(request, user=self.admin)
        members = MagicMock(); members.filter.return_value = members; members.values.return_value = members; members.annotate.return_value = members; members.order_by.return_value = []; members.count.return_value = 3
        households = MagicMock(); households.filter.return_value = households; households.annotate.return_value = households; households.values.return_value = households; households.annotate.return_value = households; households.order_by.return_value = []; households.count.return_value = 2
        with patch("apps.api.dashboard_views.HouseholdMember.objects", members), patch("apps.api.dashboard_views.Household.objects", households):
            data = DashboardPopulationView.as_view()(request).data["data"]
        self.assertEqual(data["total_population"], 3)
        self.assertIn("population_by_sex", data)
        self.assertIn("population_by_age_group", data)

    def test_quality_endpoint_exposes_only_measurable_checks(self):
        request = self.factory.get("/api/dashboard/data-quality/"); force_authenticate(request, user=self.admin)
        fake = MagicMock(); fake.filter.return_value = fake; fake.count.return_value = 0; fake.values.return_value = fake; fake.distinct.return_value = fake
        with patch("apps.api.dashboard_views.Household.objects", fake), patch("apps.api.dashboard_views.HouseholdMember.objects", fake):
            data = DashboardQualityView.as_view()(request).data["data"]
        self.assertIn("missing_gps", data); self.assertIn("poor_gps_accuracy", data)

    def test_activity_and_sync_contracts_are_available(self):
        request = self.factory.get("/api/dashboard/activity/"); force_authenticate(request, user=self.admin)
        fake = MagicMock(); fake.filter.return_value = fake; fake.count.return_value = 0; fake.values.return_value = fake; fake.distinct.return_value = fake
        with patch("apps.api.dashboard_views.User.objects", fake), patch("apps.api.dashboard_views.Household.objects", fake):
            self.assertIn("active_users_24h", DashboardActivityView.as_view()(request).data["data"])
        request = self.factory.get("/api/dashboard/sync/"); force_authenticate(request, user=self.admin)
        fake.order_by.return_value.values_list.return_value.first.return_value = None
        with patch("apps.api.dashboard_views.Household.objects", fake):
            self.assertIn("sync_queue", DashboardSyncView.as_view()(request).data["data"])

    def test_geography_rejects_invalid_bbox_and_limit(self):
        request = self.factory.get("/api/dashboard/geography/households/?bbox=1,2,3&limit=nope")
        force_authenticate(request, user=self.admin)
        response = DashboardGeographyView.as_view()(request)
        self.assertEqual(response.status_code, 400)

    def test_export_is_admin_only(self):
        request = self.factory.get("/api/dashboard/exports/households/")
        force_authenticate(request, user=User(phone="+254700000004", role="enumerator"))
        response = DashboardHouseholdExportView.as_view()(request)
        self.assertEqual(response.status_code, 403)

    @override_settings(DEBUG=False, DASHBOARD_DEV_AUTH=True)
    def test_development_login_is_disabled_when_not_debug(self):
        request = self.factory.post("/api/dashboard/dev-login/", {"name":"Demo","email":"demo@example.com","password":"x"}, format="json")
        response = DashboardDevLoginView.as_view()(request)
        self.assertEqual(response.status_code, 404)

    @override_settings(DEBUG=True, DASHBOARD_DEV_AUTH=True)
    @patch("apps.api.dashboard_views.User.objects")
    @patch("apps.api.dashboard_views.RefreshToken.for_user")
    def test_development_login_uses_existing_admin_and_returns_jwt(self, refresh_for_user, objects):
        request = self.factory.post("/api/dashboard/dev-login/", {"name":"Demo","email":"demo@example.com","password":"x"}, format="json")
        admin = User(phone="+254700000005", role="admin")
        objects.filter.return_value.order_by.return_value.first.return_value = admin
        refresh_for_user.return_value.access_token = "access"
        refresh_for_user.return_value.__str__.return_value = "refresh"
        response = DashboardDevLoginView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["mode"], "development")
        refresh_for_user.assert_called_once_with(admin)
