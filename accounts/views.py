from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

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
        if user.needs_parental_authorization:
            messages.warning(request, "Élève mineur : passez à l'accueil avec votre parent pour valider l'autorisation parentale avant de réserver.")
        return redirect("home")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def profile(request):
    """US2 – the logged-in user sees their own profile (and, for a client, subscription / authorization)."""
    from billing.services import active_subscription

    return render(request, "accounts/profile.html", {"subscription": active_subscription(request.user)})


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


@role_required(User.Role.FRONT_DESK, User.Role.MANAGER)
def authorizations(request):
    """US18 – pupils whose parental authorization is waiting for validation."""
    pupils = [u for u in User.objects.filter(role=User.Role.PUPIL).order_by("last_name") if u.is_minor]
    return render(request, "accounts/authorizations.html", {
        "pending": [u for u in pupils if u.parental_authorization_at is None],
        "done": [u for u in pupils if u.parental_authorization_at is not None],
    })


@role_required(User.Role.FRONT_DESK, User.Role.MANAGER)
@require_POST
def validate_authorization(request, pk):
    pupil = get_object_or_404(User, pk=pk, role=User.Role.PUPIL)
    pupil.parental_authorization_at = timezone.now()
    pupil.parental_authorization_by = request.user
    pupil.save(update_fields=["parental_authorization_at", "parental_authorization_by"])
    messages.success(request, f"Autorisation parentale validée pour {pupil}.")
    return redirect("accounts:authorizations")
