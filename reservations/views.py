from datetime import date, timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import client_required, role_required
from accounts.models import User

from .forms import ReservationForm, initial_from_query
from .models import Reservation
from .dashboard import build_dashboard
from .planning import DAY_END, DAY_START, daily_planning
from .pricing import compute_price
from .services import can_cancel, cancel_reservation, create_reservation, validate_booking


@client_required
def reservation_create(request):
    """US8 – a client books a room, alone or in a group."""
    if request.method == "POST":
        form = ReservationForm(request.POST)
        if form.is_valid():
            booking = form.booking_kwargs
            try:
                if "confirm" not in request.POST:
                    # Step 1: check the rules and show the price before confirming (US12).
                    validate_booking(client=request.user, **{k: v for k, v in booking.items() if k != "participants"})
                    quote = compute_price(booking["room"], booking["start"], booking["end"], client=request.user)
                    return render(request, "reservations/reservation_confirm.html",
                                  {"form": form, "booking": booking, "quote": quote})
                reservation = create_reservation(client=request.user, **booking)
            except ValidationError as exc:
                for msg in exc.messages:
                    form.add_error(None, msg)
            else:
                messages.success(request, f"Réservation confirmée pour la salle « {reservation.room} ». Montant : {reservation.price} DT.")
                return redirect("reservations:detail", pk=reservation.pk)
    else:
        form = ReservationForm(initial=initial_from_query(request.GET))
    return render(request, "reservations/reservation_form.html", {"form": form})


@client_required
def reservation_detail(request, pk):
    """The client sees the reservation they just made."""
    reservation = get_object_or_404(Reservation.objects.select_related("room"), pk=pk, client=request.user)
    return render(request, "reservations/reservation_detail.html", {"r": reservation, "can_cancel": can_cancel(reservation)})


@client_required
@require_POST
def reservation_cancel(request, pk):
    """US16 – the client cancels one of their upcoming, unpaid reservations."""
    reservation = get_object_or_404(Reservation, pk=pk, client=request.user)
    try:
        cancel_reservation(reservation, by=request.user)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    else:
        messages.success(request, "Réservation annulée : la salle est de nouveau disponible.")
    return redirect("reservations:detail", pk=pk)


@client_required
def my_reservations(request):
    """US11 – the logged-in client's reservations, upcoming first then past."""
    mine = Reservation.objects.filter(client=request.user).select_related("room")
    now = timezone.now()
    return render(request, "reservations/my_reservations.html", {
        "upcoming": mine.filter(end__gte=now).order_by("start"),
        "past": mine.filter(end__lt=now).order_by("-start"),
    })


@role_required(User.Role.FRONT_DESK, User.Role.MANAGER)
def planning(request):
    """US15 – daily planning of every room (default: today)."""
    try:
        day = date.fromisoformat(request.GET.get("date", ""))
    except ValueError:
        day = timezone.localdate()
    rows = daily_planning(day)
    return render(request, "reservations/planning.html", {
        "day": day, "rows": rows, "prev": day - timedelta(days=1), "next": day + timedelta(days=1),
        "hours": range(DAY_START, DAY_END), "count": sum(len(r.reservations) for r in rows),
        "is_today": day == timezone.localdate(),
    })


@role_required(User.Role.FRONT_DESK, User.Role.MANAGER)
@require_POST
def check_in(request, pk):
    """US20 – the front desk marks that the client has arrived."""
    reservation = get_object_or_404(Reservation, pk=pk, status=Reservation.Status.CONFIRMED)
    if timezone.localtime(reservation.start).date() != timezone.localdate():
        messages.error(request, "La présence se marque le jour de la réservation.")
    elif reservation.checked_in_at is None:
        reservation.checked_in_at = timezone.now()
        reservation.save(update_fields=["checked_in_at"])
        messages.success(request, f"Arrivée de {reservation.client} enregistrée.")
    return redirect(f"{reverse('reservations:planning')}?date={timezone.localdate():%Y-%m-%d}")


@role_required(User.Role.MANAGER)
def dashboard(request):
    """US20 – occupancy, revenue and attendance over a period (default: last 7 days)."""
    today = timezone.localdate()
    try:
        start = date.fromisoformat(request.GET.get("start", ""))
        end = date.fromisoformat(request.GET.get("end", ""))
    except ValueError:
        start, end = today - timedelta(days=6), today
    if end < start:
        start, end = end, start
    return render(request, "reservations/dashboard.html", {"d": build_dashboard(start, end)})
