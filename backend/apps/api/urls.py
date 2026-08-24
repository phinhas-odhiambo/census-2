from django.urls import path

from .views import SyncView, api_root

urlpatterns = [
    path("", api_root, name="api_root"),
    path("sync/", SyncView.as_view(), name="sync"),
]
