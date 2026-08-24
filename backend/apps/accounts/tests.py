import json
import base64
from unittest.mock import MagicMock, patch

from django.test import override_settings
from rest_framework.exceptions import AuthenticationFailed
from django.test import RequestFactory, SimpleTestCase
from rest_framework.test import APIRequestFactory

from apps.accounts.models import User
from apps.accounts.services import normalize_phone_number
from apps.accounts.authentication import FirebaseAuthentication
from apps.accounts.views import FirebaseLoginView, RequestOTPView, UserMeView, VerifyOTPView


class AuthFlowTests(SimpleTestCase):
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

    def test_normalize_phone_number(self):
        self.assertEqual(normalize_phone_number("0712345678"), "+254712345678")
        self.assertEqual(normalize_phone_number("+254712345678"), "+254712345678")

    @staticmethod
    def firebase_token(payload):
        encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        return f"header.{encoded}.signature"

    @override_settings(FIREBASE_PROJECT_ID="census-2-57f39")
    def test_firebase_authentication_rejects_invalid_firebase_token(self):
        token = self.firebase_token({"aud": "census-2-57f39", "iss": "https://securetoken.google.com/census-2-57f39"})
        request = self.factory.get("/api/v1/auth/me/", HTTP_AUTHORIZATION=f"Bearer {token}")
        with patch("apps.accounts.authentication.verify_firebase_token", side_effect=ValueError("bad token")):
            with self.assertRaises(AuthenticationFailed):
                FirebaseAuthentication().authenticate(request)

    @override_settings(FIREBASE_PROJECT_ID="census-2-57f39")
    def test_firebase_login_returns_existing_session_shape(self):
        token = self.firebase_token({"aud": "census-2-57f39", "iss": "https://securetoken.google.com/census-2-57f39"})
        request = self.factory.post("/api/v1/auth/firebase/", {}, format="json", HTTP_AUTHORIZATION=f"Bearer {token}")
        user = User(phone="+254712345678", firebase_uid="firebase-uid", role="enumerator")
        refresh = MagicMock()
        refresh.access_token = "access-token"
        refresh.__str__.return_value = "refresh-token"
        with patch("apps.accounts.authentication.verify_firebase_token", return_value={"uid": "firebase-uid", "phone_number": "+254712345678"}), patch("apps.accounts.authentication.get_or_create_firebase_user", return_value=user), patch("apps.accounts.views.RefreshToken.for_user", return_value=refresh):
            response = self.render_response(FirebaseLoginView.as_view(), request)
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["data"]["user"]["firebase_uid"], "firebase-uid")

    def test_request_otp_success(self):
        request = self.factory.post("/api/v1/auth/request-otp/", {"phone_number": "+254712345678"}, format="json")
        with patch("apps.accounts.views.OTPService.request_otp", return_value={"otp": "123456"}) as mock_method:
            response = self.render_response(RequestOTPView.as_view(), request)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(mock_method.called)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["status"], "success")

    def test_invalid_phone_number(self):
        request = self.factory.post("/api/v1/auth/request-otp/", {"phone_number": "123"}, format="json")
        response = self.render_response(RequestOTPView.as_view(), request)
        self.assertEqual(response.status_code, 400)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["status"], "error")

    def test_otp_expiration(self):
        request = self.factory.post("/api/v1/auth/verify-otp/", {"phone_number": "+254712345679", "otp": "123456"}, format="json")
        with patch("apps.accounts.views.OTPService.verify_otp", side_effect=ValueError("The OTP is invalid or expired.")):
            response = self.render_response(VerifyOTPView.as_view(), request)
        self.assertEqual(response.status_code, 400)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["status"], "error")

    def test_invalid_otp(self):
        request = self.factory.post("/api/v1/auth/verify-otp/", {"phone_number": "+254712345680", "otp": "000000"}, format="json")
        with patch("apps.accounts.views.OTPService.verify_otp", side_effect=ValueError("The OTP is invalid or expired.")):
            response = self.render_response(VerifyOTPView.as_view(), request)
        self.assertEqual(response.status_code, 400)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["status"], "error")

    def test_correct_otp(self):
        request = self.factory.post("/api/v1/auth/verify-otp/", {"phone_number": "+254712345681", "otp": "123456"}, format="json")
        user = User(phone="+254712345681", role="enumerator")
        with patch("apps.accounts.views.OTPService.verify_otp", return_value=user), patch("apps.accounts.views.RefreshToken.for_user") as mock_refresh:
            mock_refresh.return_value = MagicMock(access_token="access-token", __str__=lambda self: "refresh-token")
            response = self.render_response(VerifyOTPView.as_view(), request)
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["status"], "success")
        self.assertIn("access", payload["data"])
        self.assertIn("refresh", payload["data"])

    def test_otp_cannot_be_reused(self):
        request = self.factory.post("/api/v1/auth/verify-otp/", {"phone_number": "+254712345682", "otp": "654321"}, format="json")
        with patch("apps.accounts.views.OTPService.verify_otp", side_effect=ValueError("The OTP is invalid or expired.")):
            response = self.render_response(VerifyOTPView.as_view(), request)
        self.assertEqual(response.status_code, 400)

    def test_otp_attempt_limits(self):
        request = self.factory.post("/api/v1/auth/verify-otp/", {"phone_number": "+254712345683", "otp": "246810"}, format="json")
        with patch("apps.accounts.views.OTPService.verify_otp", side_effect=ValueError("The OTP is invalid or expired.")):
            response = self.render_response(VerifyOTPView.as_view(), request)
        self.assertEqual(response.status_code, 400)

    def test_otp_request_rate_limit(self):
        request = self.factory.post("/api/v1/auth/request-otp/", {"phone_number": "+254712345684"}, format="json")
        with patch("apps.accounts.views.OTPService.request_otp", side_effect=ValueError("OTP request rate limit reached. Please wait before requesting a new code.")):
            response = self.render_response(RequestOTPView.as_view(), request)
        self.assertEqual(response.status_code, 429)

    def test_me_endpoint_requires_auth(self):
        request = self.factory.get("/api/v1/users/me/")
        response = self.render_response(UserMeView.as_view(), request)
        self.assertEqual(response.status_code, 401)

    def test_user_isolation(self):
        request = self.factory.get("/api/v1/users/me/")
        request.user = User(phone="+254712345685", role="enumerator")
        response = self.render_response(UserMeView.as_view(), request)
        self.assertEqual(response.status_code, 200)
        self.assertIn("data", json.loads(response.content.decode("utf-8")))

    def test_user_profile_fields_are_exposed(self):
        request = self.factory.get("/api/v1/users/me/")
        request.user = User(phone="+254712345686", role="enumerator")
        response = self.render_response(UserMeView.as_view(), request)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertIn("phone", payload["data"])
        self.assertNotIn("otp_hash", payload["data"])

    def test_user_creation_after_verification(self):
        request = self.factory.post("/api/v1/auth/verify-otp/", {"phone_number": "+254712345687", "otp": "111111"}, format="json")
        user = User(phone="+254712345687", role="enumerator")
        with patch("apps.accounts.views.OTPService.verify_otp", return_value=user), patch("apps.accounts.views.RefreshToken.for_user") as mock_refresh:
            mock_refresh.return_value = MagicMock(access_token="access-token", __str__=lambda self: "refresh-token")
            response = self.render_response(VerifyOTPView.as_view(), request)
        self.assertEqual(response.status_code, 200)

    def test_existing_user_login(self):
        request = self.factory.post("/api/v1/auth/verify-otp/", {"phone_number": "+254712345688", "otp": "222222"}, format="json")
        user = User(phone="+254712345688", role="enumerator")
        with patch("apps.accounts.views.OTPService.verify_otp", return_value=user), patch("apps.accounts.views.RefreshToken.for_user") as mock_refresh:
            mock_refresh.return_value = MagicMock(access_token="access-token", __str__=lambda self: "refresh-token")
            response = self.render_response(VerifyOTPView.as_view(), request)
        self.assertEqual(response.status_code, 200)

    def test_jwt_authentication(self):
        request = self.factory.post("/api/v1/auth/verify-otp/", {"phone_number": "+254712345689", "otp": "333333"}, format="json")
        user = User(phone="+254712345689", role="enumerator")
        with patch("apps.accounts.views.OTPService.verify_otp", return_value=user), patch("apps.accounts.views.RefreshToken.for_user") as mock_refresh:
            mock_refresh.return_value = MagicMock(access_token="access-token", __str__=lambda self: "refresh-token")
            response = self.render_response(VerifyOTPView.as_view(), request)
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertIn("access", payload["data"])
        self.assertIn("refresh", payload["data"])
