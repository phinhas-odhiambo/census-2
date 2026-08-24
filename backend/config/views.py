import json

from django.http import JsonResponse
from django.db import connection


def health_check_view(request):
    database_ok = False
    postgis_ok = False

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            database_ok = cursor.fetchone() == (1,)
            cursor.execute("SELECT PostGIS_Full_Version()")
            postgis_ok = bool(cursor.fetchone())
    except Exception:
        database_ok = False
        postgis_ok = False

    status_code = 200 if database_ok and postgis_ok else 503
    return JsonResponse(
        {
            "status": "healthy" if database_ok and postgis_ok else "degraded",
            "api": "healthy" if status_code == 200 else "unhealthy",
            "database": "healthy" if database_ok else "unhealthy",
            "postgis": "healthy" if postgis_ok else "unhealthy",
        },
        status=status_code,
    )
