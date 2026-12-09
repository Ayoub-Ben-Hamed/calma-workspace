from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("inscription/", views.signup, name="signup"),
    path("connexion/", auth_views.LoginView.as_view(template_name="accounts/login.html", redirect_authenticated_user=True), name="login"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="logout"),
    path("profil/", views.profile, name="profile"),
    path("personnel/", views.staff_list, name="staff_list"),
    path("autorisations/", views.authorizations, name="authorizations"),
    path("autorisations/<int:pk>/valider/", views.validate_authorization, name="validate_authorization"),
    path("personnel/nouveau/", views.staff_create, name="staff_create"),
]
