"""Server-side Firebase token verification and local-user mapping."""

from __future__ import annotations

import json
from pathlib import Path

import firebase_admin
from django.conf import settings
from django.utils import timezone
from firebase_admin import auth, credentials

from .models import User, UserRole
from .services import normalize_phone_number


class FirebaseConfigurationError(RuntimeError):
    """Raised when Firebase Admin has not been configured on the server."""


def _firebase_app():
    if firebase_admin._apps:
        return firebase_admin.get_app()

    credential_path = getattr(settings, "FIREBASE_ADMIN_CREDENTIALS_PATH", "")
    credential_json = getattr(settings, "FIREBASE_ADMIN_CREDENTIALS_JSON", "")
    project_id = getattr(settings, "FIREBASE_PROJECT_ID", "")
    if not credential_path and not credential_json:
        raise FirebaseConfigurationError("Firebase Admin credentials are not configured.")

    if credential_json:
        try:
            credential = credentials.Certificate(json.loads(credential_json))
        except json.JSONDecodeError as exc:
            raise FirebaseConfigurationError("Firebase Admin credentials JSON is invalid.") from exc
    else:
        if not Path(credential_path).is_file():
            raise FirebaseConfigurationError("Firebase Admin credentials file was not found.")
        credential = credentials.Certificate(credential_path)

    options = {"projectId": project_id} if project_id else None
    return firebase_admin.initialize_app(credential, options)


def verify_firebase_token(token: str) -> dict:
    if not token:
        raise ValueError("Firebase ID token is required.")
    return auth.verify_id_token(token, app=_firebase_app(), check_revoked=True)


def get_or_create_firebase_user(claims: dict) -> User:
    """Map a verified Firebase identity to the existing PostgreSQL users table."""
    firebase_uid = claims.get("uid") or claims.get("sub")
    if not firebase_uid:
        raise ValueError("Firebase token does not contain a user ID.")

    phone = claims.get("phone_number")
    if not phone:
        # This application uses phone identities; accepting arbitrary request-body
        # values here would let callers impersonate another enumerator.
        raise ValueError("Firebase token does not contain a verified phone number.")
    phone = normalize_phone_number(phone)

    user = User.objects.filter(firebase_uid=firebase_uid).first()
    if user is None:
        # Safely link an existing legacy user only when Firebase has verified the
        # same phone number. Otherwise create a distinct application user.
        user = User.objects.filter(phone=phone).first()
        if user is None:
            user = User.objects.create(phone=phone, firebase_uid=firebase_uid, role=UserRole.CITIZEN)
        else:
            user.firebase_uid = firebase_uid

    user.last_login_at = timezone.now()
    user.updated_at = timezone.now()
    user.save(update_fields=["firebase_uid", "last_login_at", "updated_at"])
    return user
