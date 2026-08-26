import base64
import json
import secrets

from django.conf import settings
from rest_framework import exceptions
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework_simplejwt.authentication import JWTAuthentication

from .firebase import FirebaseConfigurationError, get_or_create_firebase_user, verify_firebase_token
from .models import User


class DashboardDemoAuthentication(BaseAuthentication):
    """Authenticate only the temporary dashboard demo bearer token.

    The path check is intentional: this credential can never authenticate a
    mobile or general API request, even while demo mode is enabled.
    """

    keyword = b"bearer"

    def authenticate_header(self, request):
        return "Bearer"

    def authenticate(self, request):
        if not getattr(settings, "DASHBOARD_DEMO_AUTH", False) or not request.path_info.startswith("/api/dashboard/"):
            return None

        header = get_authorization_header(request).split()
        if len(header) != 2 or header[0].lower() != self.keyword:
            return None

        configured_token = getattr(settings, "DASHBOARD_DEMO_TOKEN", "")
        token = header[1].decode("utf-8", errors="replace")
        if not configured_token or not secrets.compare_digest(token, configured_token):
            return None

        return User(id="00000000-0000-0000-0000-000000000001", phone="demo-dashboard", role="admin"), {"mode": "dashboard-demo"}


class PhoneJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user_id = validated_token["user_id"]
        # Keep JWT auth compatible with deployed legacy user tables. These
        # fields are sufficient for ownership/role checks and token auth.
        return User.objects.only("id", "phone", "role").filter(id=user_id).first()


class FirebaseAuthentication(BaseAuthentication):
    """Authenticate DRF requests with a verified Firebase ID token."""

    keyword = b"bearer"

    @staticmethod
    def _looks_like_firebase_token(token):
        try:
            payload = token.split(".")[1]
            payload += "=" * (-len(payload) % 4)
            claims = json.loads(base64.urlsafe_b64decode(payload).decode("utf-8"))
            project_id = getattr(settings, "FIREBASE_PROJECT_ID", "")
            return bool(project_id and claims.get("aud") == project_id and claims.get("iss") == f"https://securetoken.google.com/{project_id}")
        except (IndexError, UnicodeDecodeError, ValueError, json.JSONDecodeError):
            return False

    def authenticate(self, request):
        header = get_authorization_header(request).split()
        if not header:
            return None
        if len(header) != 2 or header[0].lower() != self.keyword:
            return None

        token = header[1].decode("utf-8")
        # Returning None lets the retained legacy JWT authenticator handle its
        # own tokens during the migration period.
        if not self._looks_like_firebase_token(token):
            return None
        try:
            claims = verify_firebase_token(token)
            return get_or_create_firebase_user(claims), claims
        except FirebaseConfigurationError as exc:
            raise exceptions.AuthenticationFailed("Firebase authentication is not configured on this server.") from exc
        except Exception as exc:
            # Firebase Admin raises several SDK-specific verification exceptions;
            # all are intentionally presented as an authentication failure.
            raise exceptions.AuthenticationFailed("Invalid or expired Firebase ID token.") from exc
