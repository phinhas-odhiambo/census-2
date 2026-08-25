from django.conf import settings


class LocalDashboardCorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        origin = request.headers.get("Origin")
        allowed_origins = set(settings.DASHBOARD_ORIGINS)
        if settings.DEBUG and settings.DASHBOARD_DEV_AUTH:
            allowed_origins.update({"http://127.0.0.1:3010", "http://localhost:3010"})
        if origin in allowed_origins:
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response["Vary"] = "Origin"
        return response
