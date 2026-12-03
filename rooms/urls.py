from django.urls import path

from . import views

app_name = "rooms"

urlpatterns = [
    path("", views.room_list, name="list"),
    path("nouvelle/", views.room_create, name="create"),
    path("recherche/", views.search, name="search"),
    path("<int:pk>/", views.room_detail, name="detail"),
    path("<int:pk>/modifier/", views.room_update, name="update"),
    path("<int:pk>/activer/", views.room_toggle, name="toggle"),
]
