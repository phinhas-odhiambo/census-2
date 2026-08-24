import json
import uuid
from datetime import date
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.accounts.models import User
from apps.households.models import Household, HouseholdLocation, HouseholdMember


class HouseholdApiTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.factory = APIRequestFactory()

    def render_response(self, view, request, *args, **kwargs):
        response = view(request, *args, **kwargs)
        try:
            response.render()
        except AssertionError:
            pass
        return response

    def setUp(self):
        self.user_a = User(id=uuid.uuid4(), phone="+254700000001", role="enumerator")
        self.user_b = User(id=uuid.uuid4(), phone="+254700000002", role="enumerator")

    def make_household(self, user, **overrides):
        return Household(
            id=uuid.uuid4(),
            household_code="HH-2026-000001",
            user=user,
            user_id=user.id,
            housing_type="permanent",
            tenure="owned",
            income_bracket="medium",
            submission_status="draft",
            **overrides,
        )

    def test_authenticated_user_can_create_household(self):
        from apps.households.views import HouseholdListCreateView

        request = self.factory.post("/api/v1/households/", {"housing_type": "permanent", "tenure": "owned", "income_bracket": "medium"}, format="json")
        force_authenticate(request, user=self.user_a)
        with patch("apps.households.views.HouseholdListCreateView._generate_household_code", return_value="HH-2026-000001"), patch("apps.households.models.Household.save", return_value=None):
            response = self.render_response(HouseholdListCreateView.as_view(), request)
        self.assertEqual(response.status_code, 201)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["status"], "success")
        self.assertTrue(payload["data"]["household_code"].startswith("HH-"))

    def test_unauthenticated_user_cannot_create_household(self):
        from apps.households.views import HouseholdListCreateView

        request = self.factory.post("/api/v1/households/", {"housing_type": "permanent"}, format="json")
        response = self.render_response(HouseholdListCreateView.as_view(), request)
        self.assertEqual(response.status_code, 401)

    def test_citizen_cannot_fetch_another_users_household(self):
        from apps.households.views import HouseholdDetailView

        household = self.make_household(self.user_b)
        request = self.factory.get(f"/api/v1/households/{household.id}/")
        force_authenticate(request, user=self.user_a)
        with patch("apps.households.views.get_object_or_404", return_value=household):
            response = self.render_response(HouseholdDetailView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 403)

    def test_user_can_update_own_household(self):
        from apps.households.views import HouseholdDetailView

        household = self.make_household(self.user_a)
        request = self.factory.patch(f"/api/v1/households/{household.id}/", {"housing_type": "semi_permanent"}, format="json")
        force_authenticate(request, user=self.user_a)
        with patch("apps.households.views.get_object_or_404", return_value=household), patch("apps.households.models.Household.save", return_value=None):
            response = self.render_response(HouseholdDetailView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(household.housing_type, "semi_permanent")

    def test_user_can_submit_own_household(self):
        from apps.households.views import HouseholdSubmitView

        household = self.make_household(self.user_a)
        request = self.factory.post(f"/api/v1/households/{household.id}/submit/")
        force_authenticate(request, user=self.user_a)
        with patch("apps.households.views.get_object_or_404", return_value=household), patch("apps.households.models.Household.save", return_value=None):
            response = self.render_response(HouseholdSubmitView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(household.submission_status, "submitted")

    def test_household_member_can_be_added_to_own_household(self):
        from apps.households.views import HouseholdMemberListCreateView

        household = self.make_household(self.user_a)
        member = HouseholdMember(id=uuid.uuid4(), household=household, household_id=household.id, name="Jane Doe", date_of_birth=date(1990, 5, 1), relationship_to_head="spouse", sex="female", marital_status="married", education_level="secondary", language="sw", employment_status="employed", occupation="Teacher")
        request = self.factory.post(f"/api/v1/households/{household.id}/members/", {"name": "Jane Doe", "date_of_birth": "1990-05-01", "relationship_to_head": "spouse", "sex": "female", "marital_status": "married", "education_level": "secondary", "language": "sw", "employment_status": "employed", "occupation": "Teacher"}, format="json")
        force_authenticate(request, user=self.user_a)
        with patch("apps.households.views.get_object_or_404", return_value=household), patch("apps.households.serializers.HouseholdMemberSerializer.save", return_value=member):
            response = self.render_response(HouseholdMemberListCreateView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 201)

    def test_user_cannot_add_member_to_another_households(self):
        from apps.households.views import HouseholdMemberListCreateView

        household = self.make_household(self.user_b)
        request = self.factory.post(f"/api/v1/households/{household.id}/members/", {"name": "Jane Doe", "date_of_birth": "1990-05-01", "relationship_to_head": "spouse"}, format="json")
        force_authenticate(request, user=self.user_a)
        with patch("apps.households.views.get_object_or_404", return_value=household):
            response = self.render_response(HouseholdMemberListCreateView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 403)

    def test_future_date_of_birth_is_rejected(self):
        from apps.households.views import HouseholdMemberListCreateView

        household = self.make_household(self.user_a)
        request = self.factory.post(f"/api/v1/households/{household.id}/members/", {"name": "Jane Doe", "date_of_birth": "2100-01-01", "relationship_to_head": "spouse"}, format="json")
        force_authenticate(request, user=self.user_a)
        with patch("apps.households.views.get_object_or_404", return_value=household):
            response = self.render_response(HouseholdMemberListCreateView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 400)

    def test_member_is_linked_to_correct_household(self):
        from apps.households.views import HouseholdMemberListCreateView

        household = self.make_household(self.user_a)
        member = HouseholdMember(id=uuid.uuid4(), household=household, household_id=household.id, name="Jane Doe", date_of_birth=date(1990, 5, 1), relationship_to_head="spouse")
        request = self.factory.post(f"/api/v1/households/{household.id}/members/", {"name": "Jane Doe", "date_of_birth": "1990-05-01", "relationship_to_head": "spouse"}, format="json")
        force_authenticate(request, user=self.user_a)
        with patch("apps.households.views.get_object_or_404", return_value=household), patch("apps.households.serializers.HouseholdMemberSerializer.save", return_value=member):
            response = self.render_response(HouseholdMemberListCreateView.as_view(), request, id=household.id)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["data"]["household_id"], str(household.id))

    def test_audit_event_is_created_for_household_submission(self):
        from apps.households.views import HouseholdSubmitView

        household = self.make_household(self.user_a)
        request = self.factory.post(f"/api/v1/households/{household.id}/submit/")
        force_authenticate(request, user=self.user_a)
        with patch("apps.households.views.get_object_or_404", return_value=household), patch("apps.accounts.services.AuditLog.write") as audit_mock, patch("apps.households.models.Household.save", return_value=None):
            response = self.render_response(HouseholdSubmitView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(audit_mock.called)


class GPSLocationApiTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.factory = APIRequestFactory()

    def render_response(self, view, request, *args, **kwargs):
        response = view(request, *args, **kwargs)
        try:
            response.render()
        except AssertionError:
            pass
        return response

    def test_gps_accuracy_is_classified_and_accepted_at_all_boundaries(self):
        from apps.households.serializers import HouseholdLocationSerializer

        expected = [(5, "good"), (10, "good"), (12, "fair"), (15, "fair"), (15.1, "poor"), (25, "poor")]
        for accuracy, gps_status in expected:
            with self.subTest(accuracy=accuracy):
                payload = {"latitude": -1.286389, "longitude": 36.817223, "accuracy": accuracy, "captured_at": "2026-08-16T15:30:00Z", "source": "GPS"}
                serializer = HouseholdLocationSerializer(data=payload)
                self.assertTrue(serializer.is_valid(), serializer.errors)
                self.assertEqual(serializer.validated_data["accuracy_status"], gps_status)
                self.assertEqual(serializer.validated_data["gps_status"], gps_status)

    def test_invalid_coordinates_are_still_rejected(self):
        from apps.households.serializers import HouseholdLocationSerializer

        for field, value in (("latitude", 91), ("longitude", 181)):
            with self.subTest(field=field):
                payload = {"latitude": -1.286389, "longitude": 36.817223, "accuracy": 25, "captured_at": "2026-08-16T15:30:00Z", "source": "GPS"}
                payload[field] = value
                serializer = HouseholdLocationSerializer(data=payload)
                self.assertFalse(serializer.is_valid())
                self.assertIn(field, serializer.errors)

    def test_location_endpoint_requires_household_ownership(self):
        from apps.households.models import Household
        from apps.households.views import HouseholdLocationView

        owner = User(id=uuid.uuid4(), phone="+254700000101", role="enumerator")
        other_user = User(id=uuid.uuid4(), phone="+254700000102", role="enumerator")
        household = Household(id=uuid.uuid4(), household_code="HH-2026-000010", user=owner, user_id=owner.id, housing_type="permanent", tenure="owned", submission_status="draft")
        request = self.factory.post(f"/api/v1/households/{household.id}/location/", {"latitude": -1.286389, "longitude": 36.817223, "accuracy": 7.5, "captured_at": "2026-08-16T15:30:00Z", "source": "GPS"}, format="json")
        force_authenticate(request, user=other_user)
        with patch("apps.households.views.get_object_or_404", return_value=household):
            response = self.render_response(HouseholdLocationView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 403)

    def test_location_endpoint_builds_postgis_geometry(self):
        from apps.households.models import Household
        from apps.households.views import HouseholdLocationView

        user = User(id=uuid.uuid4(), phone="+254700000103", role="enumerator")
        household = Household(id=uuid.uuid4(), household_code="HH-2026-000011", user=user, user_id=user.id, housing_type="permanent", tenure="owned", submission_status="draft")
        request = self.factory.post(f"/api/v1/households/{household.id}/location/", {"latitude": -1.286389, "longitude": 36.817223, "accuracy": 7.5, "captured_at": "2026-08-16T15:30:00Z", "source": "GPS"}, format="json")
        force_authenticate(request, user=user)

        class FakeCursor:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                return False

            def execute(self, sql, params=None):
                self.sql = sql
                self.params = params
                return None

            def fetchone(self):
                return ("INSIDE",)

        with patch("apps.households.views.get_object_or_404", return_value=household), patch("apps.households.views.HouseholdLocationView._validate_enumeration_area", return_value="INSIDE"), patch("apps.households.views.HouseholdLocationView._detect_duplicate_location", return_value="CLEAR"), patch("apps.households.views.connection.cursor", return_value=FakeCursor()), patch("apps.households.views.AuditLog.write"):
            response = self.render_response(HouseholdLocationView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["data"]["gps_status"], "good")
        self.assertEqual(payload["data"]["accuracy_status"], "good")
        self.assertEqual(payload["data"]["geometry"]["type"], "Point")
        self.assertEqual(payload["data"]["geometry"]["coordinates"][0], 36.817223)
        self.assertEqual(payload["data"]["geometry"]["coordinates"][1], -1.286389)

    def test_location_endpoint_accepts_poor_accuracy(self):
        from apps.households.models import Household
        from apps.households.views import HouseholdLocationView

        user = User(id=uuid.uuid4(), phone="+254700000104", role="enumerator")
        household = Household(id=uuid.uuid4(), household_code="HH-2026-000012", user=user, user_id=user.id, housing_type="permanent", tenure="owned", submission_status="draft")
        request = self.factory.post(f"/api/v1/households/{household.id}/location/", {"latitude": -1.286389, "longitude": 36.817223, "accuracy": 25, "captured_at": "2026-08-16T15:30:00Z", "source": "GPS"}, format="json")
        force_authenticate(request, user=user)

        class FakeCursor:
            def __enter__(self): return self
            def __exit__(self, exc_type, exc_val, exc_tb): return False
            def execute(self, sql, params=None): self.sql, self.params = sql, params
            def fetchone(self): return ("INSIDE",)

        with patch("apps.households.views.get_object_or_404", return_value=household), patch("apps.households.views.HouseholdLocationView._validate_enumeration_area", return_value="INSIDE"), patch("apps.households.views.HouseholdLocationView._detect_duplicate_location", return_value="CLEAR"), patch("apps.households.views.connection.cursor", return_value=FakeCursor()), patch("apps.households.views.AuditLog.write"):
            response = self.render_response(HouseholdLocationView.as_view(), request, id=household.id)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.content.decode("utf-8"))["data"]["gps_status"], "poor")


class OfflineSyncApiTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.factory = APIRequestFactory()

    def render_response(self, view, request, *args, **kwargs):
        response = view(request, *args, **kwargs)
        try:
            response.render()
        except AssertionError:
            pass
        return response

    def _make_user(self, phone=None):
        return User(id=uuid.uuid4(), phone=phone or f"+254700{uuid.uuid4().hex[:6]}", role="enumerator")

    def test_offline_household_create_sync_is_idempotent(self):
        from apps.api.views import SyncView
        from unittest.mock import MagicMock

        user = self._make_user("+254700000201")
        client_uuid = str(uuid.uuid4())
        created = Household(id=uuid.uuid4(), household_code="HH-2026-000201", user=user, user_id=user.id, housing_type="permanent", tenure="owned", income_bracket="medium", submission_status="draft", client_uuid=client_uuid, version=1)

        with patch("apps.api.views.Household.objects.filter") as filter_mock, patch("apps.api.views.Household.objects.create", return_value=created) as create_mock, patch("apps.api.views.AuditLog.write"):
            filter_mock.return_value.first.return_value = None
            payload = {
                "device_id": "device-01",
                "client_timestamp": "2026-08-16T12:00:00Z",
                "operations": [{
                    "operation_id": "op-001",
                    "entity": "household",
                    "action": "CREATE",
                    "client_uuid": client_uuid,
                    "version": 1,
                    "data": {"housing_type": "permanent", "tenure": "owned", "income_bracket": "medium"},
                }],
            }
            request = self.factory.post("/api/v1/sync/", payload, format="json")
            force_authenticate(request, user=user)
            response = self.render_response(SyncView.as_view(), request)
            self.assertEqual(response.status_code, 200)
            body = json.loads(response.content.decode("utf-8"))
            self.assertEqual(body["results"][0]["status"], "CREATED")
            self.assertTrue(create_mock.called)

            filter_mock.return_value.first.return_value = created
            retry = self.factory.post("/api/v1/sync/", payload, format="json")
            force_authenticate(retry, user=user)
            retry_response = self.render_response(SyncView.as_view(), retry)
            retry_body = json.loads(retry_response.content.decode("utf-8"))
            self.assertEqual(retry_body["results"][0]["status"], "ALREADY_SYNCED")

    def test_member_sync_resolves_household_client_uuid(self):
        from apps.api.views import SyncView

        user = self._make_user("+254700000202")
        household_uuid = str(uuid.uuid4())
        household = Household(id=uuid.uuid4(), household_code="HH-2026-000201", user=user, user_id=user.id, housing_type="permanent", tenure="owned", submission_status="draft", client_uuid=household_uuid, version=1)
        member = HouseholdMember(id=uuid.uuid4(), household=household, client_uuid=str(uuid.uuid4()), name="Jane Doe", relationship_to_head="spouse", date_of_birth=date(1990, 5, 1), sex="female", version=1)

        with patch("apps.api.views.Household.objects.filter") as household_filter, patch("apps.api.views.HouseholdMember.objects.filter") as member_filter, patch("apps.api.views.HouseholdMember.objects.create", return_value=member):
            household_filter.return_value.first.return_value = household
            member_filter.return_value.first.return_value = None
            payload = {
                "device_id": "device-02",
                "client_timestamp": "2026-08-16T12:10:00Z",
                "operations": [{
                    "operation_id": "op-002",
                    "entity": "household_member",
                    "action": "CREATE",
                    "client_uuid": str(uuid.uuid4()),
                    "version": 1,
                    "data": {
                        "household_client_uuid": household_uuid,
                        "name": "Jane Doe",
                        "relationship_to_head": "spouse",
                        "date_of_birth": "1990-05-01",
                        "sex": "female",
                    },
                }],
            }
            request = self.factory.post("/api/v1/sync/", payload, format="json")
            force_authenticate(request, user=user)
            response = self.render_response(SyncView.as_view(), request)
            self.assertEqual(response.status_code, 200)
            body = json.loads(response.content.decode("utf-8"))
            self.assertEqual(body["results"][0]["status"], "CREATED")

    def test_poor_accuracy_location_sync_is_accepted(self):
        from apps.api.views import SyncView
        from unittest.mock import MagicMock

        user = self._make_user("+254700000204")
        household_uuid = str(uuid.uuid4())
        location_uuid = str(uuid.uuid4())
        household = Household(id=uuid.uuid4(), household_code="HH-2026-000204", user=user, user_id=user.id, client_uuid=household_uuid, version=1)
        location = HouseholdLocation(id=uuid.uuid4(), household=household, client_uuid=location_uuid, version=1)
        payload = {
            "device_id": "device-04",
            "client_timestamp": "2026-08-16T12:30:00Z",
            "operations": [{
                "operation_id": "op-004",
                "entity": "location",
                "action": "CREATE",
                "client_uuid": location_uuid,
                "version": 1,
                "data": {
                    "household_client_uuid": household_uuid,
                    "latitude": -1.286389,
                    "longitude": 36.817223,
                    "accuracy": 25,
                    "accuracy_status": "poor",
                    "captured_at": "2026-08-16T15:30:00Z",
                    "source": "GPS",
                },
            }],
        }
        with patch("apps.api.views.Household.objects.filter") as household_filter, patch("apps.api.views.HouseholdLocation.objects.filter") as location_filter, patch("apps.api.views.HouseholdLocation.objects.create", return_value=location) as create_mock:
            household_filter.return_value.first.return_value = household
            location_filter.return_value.first.return_value = None
            request = self.factory.post("/api/v1/sync/", payload, format="json")
            force_authenticate(request, user=user)
            response = self.render_response(SyncView.as_view(), request)
        body = json.loads(response.content.decode("utf-8"))
        self.assertEqual(body["results"][0]["status"], "CREATED")
        self.assertTrue(create_mock.called)
        self.assertEqual(create_mock.call_args.kwargs["gps_accuracy_status"], "poor")

    def test_stale_version_returns_conflict(self):
        from apps.api.views import SyncView

        user = self._make_user("+254700000203")
        client_uuid = str(uuid.uuid4())
        household = Household(id=uuid.uuid4(), household_code="HH-2026-000202", user=user, user_id=user.id, housing_type="permanent", tenure="owned", submission_status="draft", client_uuid=client_uuid, version=5)
        household.save = lambda **kwargs: None

        with patch("apps.api.views.Household.objects.filter") as household_filter:
            household_filter.return_value.first.return_value = household
            payload = {
                "device_id": "device-03",
                "client_timestamp": "2026-08-16T12:20:00Z",
                "operations": [{
                    "operation_id": "op-003",
                    "entity": "household",
                    "action": "UPDATE",
                    "client_uuid": client_uuid,
                    "version": 3,
                    "data": {"housing_type": "semi_permanent"},
                }],
            }
            request = self.factory.post("/api/v1/sync/", payload, format="json")
            force_authenticate(request, user=user)
            response = self.render_response(SyncView.as_view(), request)
            self.assertEqual(response.status_code, 200)
            body = json.loads(response.content.decode("utf-8"))
            self.assertEqual(body["results"][0]["status"], "CONFLICT")
            self.assertEqual(body["results"][0]["server_version"], 5)

    def test_unauthorized_user_cannot_sync_another_users_record(self):
        from apps.api.views import SyncView

        owner_user = self._make_user("+254700000204")
        other_user = self._make_user("+254700000205")
        client_uuid = str(uuid.uuid4())
        household = Household(id=uuid.uuid4(), household_code="HH-2026-000203", user=owner_user, user_id=owner_user.id, housing_type="permanent", tenure="owned", submission_status="draft", client_uuid=client_uuid, version=1)

        with patch("apps.api.views.Household.objects.filter") as household_filter:
            household_filter.return_value.first.return_value = household
            payload = {
                "device_id": "device-04",
                "client_timestamp": "2026-08-16T12:30:00Z",
                "operations": [{
                    "operation_id": "op-004",
                    "entity": "household",
                    "action": "UPDATE",
                    "client_uuid": client_uuid,
                    "version": 1,
                    "data": {"housing_type": "temporary"},
                }],
            }
            request = self.factory.post("/api/v1/sync/", payload, format="json")
            force_authenticate(request, user=other_user)
            response = self.render_response(SyncView.as_view(), request)
            self.assertEqual(response.status_code, 200)
            body = json.loads(response.content.decode("utf-8"))
            self.assertEqual(body["results"][0]["status"], "REJECTED")

    def test_batch_still_returns_partial_results(self):
        from apps.api.views import SyncView

        user = self._make_user("+254700000206")
        payload = {
            "device_id": "device-05",
            "client_timestamp": "2026-08-16T12:40:00Z",
            "operations": [
                {
                    "operation_id": "op-005",
                    "entity": "household",
                    "action": "CREATE",
                    "client_uuid": str(uuid.uuid4()),
                    "version": 1,
                    "data": {"housing_type": "temporary", "tenure": "rented"},
                },
                {
                    "operation_id": "op-006",
                    "entity": "household",
                    "action": "UPDATE",
                    "client_uuid": str(uuid.uuid4()),
                    "version": 1,
                    "data": {"housing_type": "semi_permanent"},
                },
            ],
        }
        created = Household(id=uuid.uuid4(), household_code="HH-2026-000204", user=user, user_id=user.id, housing_type="temporary", tenure="rented", submission_status="draft", client_uuid=payload["operations"][0]["client_uuid"], version=1)
        with patch("apps.api.views.Household.objects.filter") as filter_mock, patch("apps.api.views.Household.objects.create", return_value=created):
            filter_mock.return_value.first.return_value = None
            request = self.factory.post("/api/v1/sync/", payload, format="json")
            force_authenticate(request, user=user)
            response = self.render_response(SyncView.as_view(), request)
            self.assertEqual(response.status_code, 200)
            body = json.loads(response.content.decode("utf-8"))
            self.assertEqual(len(body["results"]), 2)
            self.assertIn(body["results"][0]["status"], {"CREATED", "REJECTED"})
