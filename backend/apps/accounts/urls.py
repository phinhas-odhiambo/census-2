from django.urls import path

from .views import FirebaseLoginView, RequestOTPView, UserMeView, VerifyOTPView

urlpatterns = [
    path("request-otp/", RequestOTPView.as_view(), name="request_otp"),
    path("verify-otp/", VerifyOTPView.as_view(), name="verify_otp"),
    path("firebase/", FirebaseLoginView.as_view(), name="firebase_login"),
    path("me/", UserMeView.as_view(), name="user_me"),
]
