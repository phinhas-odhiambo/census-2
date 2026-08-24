import os
import random
import re
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db import connection, models
from django.utils import timezone

from .models import User, UserRole

OTP_REQUEST_LIMIT = int(os.getenv("OTP_REQUEST_LIMIT", "3"))
OTP_VERIFY_LIMIT = int(os.getenv("OTP_VERIFY_LIMIT", "5"))
OTP_EXPIRY_SECONDS = int(os.getenv("OTP_EXPIRY_SECONDS", "300"))
OTP_REQUEST_COOLDOWN_SECONDS = int(os.getenv("OTP_REQUEST_COOLDOWN_SECONDS", "60"))
OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))
OTP_PROVIDER = os.getenv("OTP_PROVIDER", "mock").lower()


class OTPProvider:
    def send(self, phone_number, otp):
        raise NotImplementedError


class MockOTPProvider(OTPProvider):
    def send(self, phone_number, otp):
        if settings.DEBUG:
            return {"status": "mocked", "phone_number": phone_number, "otp": otp}
        return {"status": "mocked", "phone_number": phone_number}


class SMSOTPProvider(OTPProvider):
    def send(self, phone_number, otp):
        raise NotImplementedError("Production OTP provider must be configured.")


class AuditLog:
    @staticmethod
    def write(entity_type, action, details=None, actor_user_id=None, entity_id=None):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO audit_logs (entity_type, entity_id, actor_user_id, action, details)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [entity_type, entity_id, actor_user_id, action, details or {}],
            )


class OtpVerification(models.Model):
    class Meta:
        db_table = "otp_verifications"
        managed = False

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(User, null=True, blank=True, db_column="user_id", to_field="id", on_delete=models.CASCADE, related_name="otp_records")
    phone = models.TextField()
    otp_hash = models.TextField()
    otp_expires_at = models.DateTimeField()
    status = models.TextField(default="pending")
    attempts = models.IntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)


def normalize_phone_number(phone_number):
    if not phone_number:
        raise ValueError("Phone number is required.")
    digits = re.sub(r"\D", "", str(phone_number).strip())
    if len(digits) < 9:
        raise ValueError("Phone number is invalid.")
    if digits.startswith("0"):
        digits = "254" + digits[1:]
    if digits.startswith("+254"):
        digits = digits[1:]
    if not digits.startswith("254"):
        raise ValueError("Only Kenyan phone numbers are supported.")
    if len(digits) != 12:
        raise ValueError("Phone number is invalid.")
    return "+" + digits


def generate_otp_code(length=6):
    return "".join(str(random.randint(0, 9)) for _ in range(length))


class OTPService:
    def __init__(self):
        self.provider = MockOTPProvider() if OTP_PROVIDER == "mock" else SMSOTPProvider()

    def _get_or_create_user(self, phone_number):
        user = User.objects.filter(phone=phone_number).first()
        if user is None:
            user = User.objects.create(phone=phone_number, role=UserRole.CITIZEN)
        return user

    def _latest_otp_record(self, phone_number):
        return OtpVerification.objects.filter(phone=phone_number).order_by("-created_at").first()

    def request_otp(self, phone_number):
        normalized_phone = normalize_phone_number(phone_number)
        user = self._get_or_create_user(normalized_phone)

        last_record = self._latest_otp_record(normalized_phone)
        if last_record and last_record.status == "pending":
            cooldown_deadline = last_record.created_at + timedelta(seconds=OTP_REQUEST_COOLDOWN_SECONDS)
            if timezone.now() < cooldown_deadline:
                raise ValueError("OTP request rate limit reached. Please wait before requesting a new code.")

        otp_code = generate_otp_code()
        otp_hash = make_password(otp_code)
        expires_at = timezone.now() + timedelta(seconds=OTP_EXPIRY_SECONDS)

        record = OtpVerification.objects.create(
            user=user,
            phone=normalized_phone,
            otp_hash=otp_hash,
            otp_expires_at=expires_at,
            status="pending",
            attempts=0,
            verified_at=None,
        )

        self.provider.send(normalized_phone, otp_code)
        AuditLog.write("otp_verification", "otp_requested", {"phone": normalized_phone}, actor_user_id=user.id, entity_id=record.id)
        return {"otp": otp_code if settings.DEBUG else None, "record": record, "user": user}

    def verify_otp(self, phone_number, otp_code):
        normalized_phone = normalize_phone_number(phone_number)
        user = User.objects.filter(phone=normalized_phone).first()
        if user is None:
            raise ValueError("The phone number is not registered.")

        record = self._latest_otp_record(normalized_phone)
        if not record:
            raise ValueError("The OTP is invalid or expired.")

        if record.status in {"verified", "expired", "failed"}:
            raise ValueError("The OTP is invalid or expired.")

        if record.otp_expires_at < timezone.now():
            record.status = "expired"
            record.save(update_fields=["status", "updated_at"])
            AuditLog.write("otp_verification", "otp_failed", {"phone": normalized_phone, "reason": "expired"}, actor_user_id=user.id, entity_id=record.id)
            raise ValueError("The OTP is invalid or expired.")

        if record.attempts >= OTP_MAX_ATTEMPTS:
            record.status = "failed"
            record.save(update_fields=["status", "updated_at"])
            AuditLog.write("otp_verification", "otp_failed", {"phone": normalized_phone, "reason": "attempt_limit"}, actor_user_id=user.id, entity_id=record.id)
            raise ValueError("The OTP is invalid or expired.")

        if not check_password(otp_code, record.otp_hash):
            record.attempts = (record.attempts or 0) + 1
            if record.attempts >= OTP_MAX_ATTEMPTS:
                record.status = "failed"
            record.save(update_fields=["attempts", "status", "updated_at"])
            AuditLog.write("otp_verification", "otp_failed", {"phone": normalized_phone, "attempts": record.attempts}, actor_user_id=user.id, entity_id=record.id)
            raise ValueError("The OTP is invalid or expired.")

        record.status = "verified"
        record.verified_at = timezone.now()
        record.save(update_fields=["status", "verified_at", "updated_at"])
        user.last_login_at = timezone.now()
        user.updated_at = timezone.now()
        user.save(update_fields=["last_login_at", "updated_at"])
        AuditLog.write("otp_verification", "otp_verified", {"phone": normalized_phone}, actor_user_id=user.id, entity_id=record.id)
        return user
