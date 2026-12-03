from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .decorators import role_required
from .forms import SignUpForm, StaffCreationForm
from .models import User


def signup(request):
    """US1 – a visitor creates an account by picking one of the 4 client profiles."""
    if request.user.is_authenticated:
        return redirect("home")
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Bienvenue {user} ! Votre compte a été créé.")
        return redirect("home")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def profile(request):
    """US2 – the logged-in user sees their own profile."""
    return render(request, "accounts/profile.html")


@role_required(User.Role.MANAGER)
def staff_list(request):
    """US3 – the manager lists the staff accounts."""
    staff = User.objects.filter(role__in=User.STAFF_ROLES).order_by("role", "username")
    return render(request, "accounts/staff_list.html", {"staff": staff})


@role_required(User.Role.MANAGER)
def staff_create(request):
    """US3 – the manager creates a staff account."""
    form = StaffCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        member = form.save()
        messages.success(request, f"Compte {member.get_role_display()} « {member.username} » créé.")
        return redirect("accounts:staff_list")
    return render(request, "accounts/staff_form.html", {"form": form})
