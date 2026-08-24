import uuid

from django.db import migrations, models
from django.utils import timezone


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        # These models represent tables created by the existing SQL migrations.
        # managed=False records Django's model state without recreating any table.
        migrations.CreateModel(
            name="User",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("phone", models.TextField(unique=True)),
                ("firebase_uid", models.TextField(blank=True, null=True, unique=True)),
                ("role", models.TextField(choices=[("enumerator", "CITIZEN"), ("admin", "ADMIN")], default="enumerator")),
                ("created_at", models.DateTimeField(default=timezone.now)),
                ("updated_at", models.DateTimeField(default=timezone.now)),
                ("last_login_at", models.DateTimeField(blank=True, null=True)),
                ("deleted_at", models.DateTimeField(blank=True, null=True)),
            ],
            options={"db_table": "users", "managed": False},
        ),
        migrations.CreateModel(
            name="OtpVerification",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, primary_key=True, serialize=False)),
                ("phone", models.TextField()),
                ("otp_hash", models.TextField()),
                ("otp_expires_at", models.DateTimeField()),
                ("status", models.TextField(default="pending")),
                ("attempts", models.IntegerField(default=0)),
                ("verified_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(default=timezone.now)),
                ("updated_at", models.DateTimeField(default=timezone.now)),
                ("user", models.ForeignKey(blank=True, db_column="user_id", null=True, on_delete=models.deletion.CASCADE, related_name="otp_records", to="accounts.user")),
            ],
            options={"db_table": "otp_verifications", "managed": False},
        ),
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    IF to_regclass('public.users') IS NOT NULL THEN
                        ALTER TABLE users ADD COLUMN IF NOT EXISTS firebase_uid TEXT;
                        EXECUTE 'CREATE UNIQUE INDEX IF NOT EXISTS users_firebase_uid_unique '
                            || 'ON users (firebase_uid) WHERE firebase_uid IS NOT NULL';
                    END IF;
                END $$;
            """,
            reverse_sql="""
                DO $$
                BEGIN
                    IF to_regclass('public.users') IS NOT NULL THEN
                        DROP INDEX IF EXISTS users_firebase_uid_unique;
                        ALTER TABLE users DROP COLUMN IF EXISTS firebase_uid;
                    END IF;
                END $$;
            """,
        ),
    ]
