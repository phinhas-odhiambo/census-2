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
