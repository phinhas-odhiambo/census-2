from django.urls import path

from .views import DemoLoginView, FirebaseLoginView, RequestOTPView, UserMeView, VerifyOTPView

urlpatterns = [
    path("request-otp/", RequestOTPView.as_view(), name="request_otp"),
    path("verify-otp/", VerifyOTPView.as_view(), name="verify_otp"),
    path("firebase/", FirebaseLoginView.as_view(), name="firebase_login"),
    path("demo/", DemoLoginView.as_view(), name="demo_login"),
    path("me/", UserMeView.as_view(), name="user_me"),
]
