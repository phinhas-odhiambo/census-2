import uuid

from django.db import models
from django.utils import timezone


class UserRole:
    CITIZEN = "enumerator"
    ADMIN = "admin"
    ROLE_CHOICES = ((CITIZEN, "CITIZEN"), (ADMIN, "ADMIN"))


class User(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone = models.TextField(unique=True)
    # Nullable so existing OTP/JWT users remain valid while they are migrated.
    firebase_uid = models.TextField(unique=True, null=True, blank=True)
    role = models.TextField(choices=UserRole.ROLE_CHOICES, default=UserRole.CITIZEN)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)
    last_login_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "users"
        managed = False

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def __str__(self):
        return self.phone
