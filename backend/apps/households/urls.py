from django.urls import path

from .views import (
    HouseholdDetailView,
    HouseholdListCreateView,
    HouseholdLocationView,
    HouseholdMemberDetailView,
    HouseholdMemberListCreateView,
    HouseholdSubmitView,
)

urlpatterns = [
    path("", HouseholdListCreateView.as_view(), name="household-list-create"),
    path("<uuid:id>/", HouseholdDetailView.as_view(), name="household-detail"),
    path("<uuid:id>/submit/", HouseholdSubmitView.as_view(), name="household-submit"),
    path("<uuid:id>/location/", HouseholdLocationView.as_view(), name="household-location"),
    path("<uuid:id>/members/", HouseholdMemberListCreateView.as_view(), name="household-member-list-create"),
    path("<uuid:id>/members/<uuid:member_id>/", HouseholdMemberDetailView.as_view(), name="household-member-detail"),
]
