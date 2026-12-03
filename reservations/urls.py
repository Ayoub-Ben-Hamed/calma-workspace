from django.urls import path

from . import views

app_name = "reservations"

urlpatterns = [
    path("nouvelle/", views.reservation_create, name="create"),
    path("<int:pk>/", views.reservation_detail, name="detail"),
]
