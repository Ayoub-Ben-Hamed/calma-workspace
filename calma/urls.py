"""
URL configuration for calma project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
"""
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("admin/", admin.site.urls),
    path("compte/", include("accounts.urls")),
    path("salles/", include("rooms.urls")),
    path("reservations/", include("reservations.urls")),
    path("caisse/", include("billing.urls")),
    path("notifications/", include("notifications.urls")),
]
