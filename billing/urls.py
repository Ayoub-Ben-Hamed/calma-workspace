from django.urls import path

from . import views

app_name = "billing"

urlpatterns = [
    path("", views.to_collect, name="to_collect"),
    path("abonnements/", views.subscriptions, name="subscriptions"),
    path("encaisser/<int:pk>/", views.collect, name="collect"),
    path("recu/<int:pk>/", views.receipt, name="receipt"),
    path("recu/<int:pk>/pdf/", views.receipt_pdf, name="receipt_pdf"),
]
