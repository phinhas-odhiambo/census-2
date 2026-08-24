from django.urls import path

from .dashboard_views import (
    DashboardActivityView,
    DashboardDevLoginView,
    DashboardGeographyView,
    DashboardHouseholdExportView,
    DashboardHouseholdListView,
    DashboardOverviewView,
    DashboardPopulationExportView,
    DashboardPopulationView,
    DashboardQualityView,
    DashboardSyncView,
)

urlpatterns = [
    path("dev-login/", DashboardDevLoginView.as_view(), name="dashboard-dev-login"),
    path("overview/", DashboardOverviewView.as_view(), name="dashboard-overview"),
    path("households/", DashboardHouseholdListView.as_view(), name="dashboard-households"),
    path("population/", DashboardPopulationView.as_view(), name="dashboard-population"),
    path("geography/households/", DashboardGeographyView.as_view(), name="dashboard-geography-households"),
    path("data-quality/", DashboardQualityView.as_view(), name="dashboard-data-quality"),
    path("activity/", DashboardActivityView.as_view(), name="dashboard-activity"),
    path("sync/", DashboardSyncView.as_view(), name="dashboard-sync"),
    path("exports/households/", DashboardHouseholdExportView.as_view(), name="dashboard-export-households"),
    path("exports/population/", DashboardPopulationExportView.as_view(), name="dashboard-export-population"),
]
