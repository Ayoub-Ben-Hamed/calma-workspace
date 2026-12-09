from django.urls import path

from . import views

app_name = "reservations"

urlpatterns = [
    path("", views.my_reservations, name="mine"),
    path("nouvelle/", views.reservation_create, name="create"),
    path("<int:pk>/", views.reservation_detail, name="detail"),
    path("<int:pk>/annuler/", views.reservation_cancel, name="cancel"),
    path("planning/", views.planning, name="planning"),
    path("<int:pk>/arrivee/", views.check_in, name="check_in"),
    path("tableau-de-bord/", views.dashboard, name="dashboard"),
]
