import uuid

from django.contrib.gis.db import models as gis_models
from django.db import models
from django.utils import timezone

from apps.accounts.models import User


class Household(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household_code = models.TextField(unique=True)
    user = models.ForeignKey(User, db_column="user_id", to_field="id", on_delete=models.PROTECT, related_name="households")
    client_uuid = models.UUIDField(unique=True, null=True, blank=True, db_index=True)
    tenure = models.TextField(null=True, blank=True)
    income_bracket = models.TextField(null=True, blank=True)
    water_access = models.BooleanField(default=False)
    electricity_access = models.BooleanField(default=False)
    internet_access = models.BooleanField(default=False)
    geom = models.JSONField(null=True, blank=True)
    gps_accuracy_m = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    photo_url = models.TextField(null=True, blank=True)
    synced = models.BooleanField(default=False)
    field_visit_scheduled = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)
    housing_type = models.TextField(null=True, blank=True)
    submission_status = models.TextField(default="draft")
    last_synced_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    version = models.IntegerField(default=1)
    location_validation_status = models.TextField(default="pending")

    class Meta:
        db_table = "households"
        managed = False

    def __str__(self):
        return self.household_code or str(self.id)


class HouseholdMember(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(Household, db_column="household_id", to_field="id", on_delete=models.CASCADE, related_name="members")
    client_uuid = models.UUIDField(unique=True, null=True, blank=True, db_index=True)
    name = models.TextField(null=True, blank=True)
    relationship_to_head = models.TextField(null=True, blank=True)
    age = models.SmallIntegerField(null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    race = models.TextField(null=True, blank=True)
    education_level = models.TextField(null=True, blank=True)
    marital_status = models.TextField(null=True, blank=True)
    language = models.TextField(null=True, blank=True)
    employment_status = models.TextField(null=True, blank=True)
    occupation = models.TextField(null=True, blank=True)
    sex = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)
    deleted_at = models.DateTimeField(null=True, blank=True)
    version = models.IntegerField(default=1)

    class Meta:
        db_table = "household_members"
        managed = False

    def __str__(self):
        return self.name or str(self.id)


class HouseholdLocation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(Household, db_column="household_id", to_field="id", on_delete=models.CASCADE, related_name="location")
    client_uuid = models.UUIDField(unique=True, null=True, blank=True, db_index=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    geometry = gis_models.GeometryField(srid=4326)
    gps_accuracy_m = models.DecimalField(max_digits=6, decimal_places=2)
    gps_accuracy_status = models.TextField(default="good")
    captured_at = models.DateTimeField(default=timezone.now)
    source = models.TextField(default="GPS")
    validation_status = models.TextField(default="pending")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)
    version = models.IntegerField(default=1)

    class Meta:
        db_table = "household_locations"
        managed = False


class EnumerationArea(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.TextField(unique=True)
    name = models.TextField()
    boundary_id = models.UUIDField(null=True, blank=True)
    geom = gis_models.GeometryField(srid=4326)
    status = models.TextField(default="active")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "enumeration_areas"
        managed = False
