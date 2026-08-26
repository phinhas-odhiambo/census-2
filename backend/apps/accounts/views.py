from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .authentication import FirebaseAuthentication, PhoneJWTAuthentication
from .models import User
from .permissions import IsOwnerOrAdmin
from .serializers import OTPVerificationSerializer, PhoneNumberSerializer, UserSerializer
from .services import OTPService, normalize_phone_number


class CensusAPIView(APIView):
    def initialize_request(self, request, *args, **kwargs):
        drf_request = super().initialize_request(request, *args, **kwargs)
        original_user = getattr(request, "user", None)
        if original_user is not None:
            drf_request.user = original_user
        return drf_request

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if hasattr(response, "render") and not getattr(response, "is_rendered", False):
            try:
                response.render()
            except AssertionError:
                pass
        return response


class RequestOTPView(CensusAPIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = PhoneNumberSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"status": "error", "code": "INVALID_PHONE", "message": "The phone number is invalid."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            service = OTPService()
            result = service.request_otp(serializer.validated_data["phone_number"])
            payload = {"status": "success", "data": {"message": "OTP sent successfully."}}
            if result.get("otp"):
                payload["data"]["debug_otp"] = result["otp"]
            return Response(payload, status=status.HTTP_200_OK)
        except ValueError as exc:
            code = "OTP_REQUEST_LIMITED" if "rate limit" in str(exc).lower() else "OTP_REQUEST_FAILED"
            return Response({"status": "error", "code": code, "message": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS if code == "OTP_REQUEST_LIMITED" else status.HTTP_400_BAD_REQUEST)


class VerifyOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = OTPVerificationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"status": "error", "code": "INVALID_INPUT", "message": "Phone number and OTP are required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            service = OTPService()
            user = service.verify_otp(serializer.validated_data["phone_number"], serializer.validated_data["otp"])
            refresh = RefreshToken.for_user(user)
            return Response(
                {
                    "status": "success",
                    "data": {
                        "access": str(refresh.access_token),
                        "refresh": str(refresh),
                        "user": UserSerializer(user).data,
                    },
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as exc:
            return Response({"status": "error", "code": "INVALID_OTP", "message": "The OTP is invalid or expired."}, status=status.HTTP_400_BAD_REQUEST)


class UserMeView(CensusAPIView):
    authentication_classes = [FirebaseAuthentication, PhoneJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return Response({"status": "success", "data": UserSerializer(request.user).data}, status=status.HTTP_200_OK)


class FirebaseLoginView(CensusAPIView):
    """Verify a Firebase bearer token and return the existing JWT-shaped session."""

    authentication_classes = [FirebaseAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        refresh = RefreshToken.for_user(request.user)
        return Response(
            {
                "status": "success",
                "data": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                    "user": UserSerializer(request.user).data,
                },
            },
            status=status.HTTP_200_OK,
        )


class DemoLoginView(CensusAPIView):
    """Feature-flagged preview login; real authentication remains unchanged."""

    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        if not getattr(settings, "DASHBOARD_DEMO_AUTH", False):
            return Response({"status": "error", "code": "DEMO_AUTH_DISABLED", "message": "Demo authentication is disabled."}, status=status.HTTP_404_NOT_FOUND)
        name = str(request.data.get("name", "")).strip()
        email = str(request.data.get("email", "")).strip()
        password = str(request.data.get("password", ""))
        if not name or not email or "@" not in email or not password:
            return Response({"status": "error", "code": "INVALID_INPUT", "message": "Name, email, and password are required."}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.filter(role="enumerator", deleted_at__isnull=True).only("id", "phone", "role").order_by("created_at").first()
        if not user:
            return Response({"status": "error", "code": "NO_ENUMERATOR_ACCOUNT", "message": "No enumerator account is available for demo authentication."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        refresh = RefreshToken.for_user(user)
        return Response({"status": "success", "data": {"access": str(refresh.access_token), "refresh": str(refresh), "user": {"id": str(user.id), "phone": user.phone, "role": user.role}, "mode": "demo", "display_name": name, "email": email}}, status=status.HTTP_200_OK)
