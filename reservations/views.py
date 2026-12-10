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
                                  {"form": form, "booking": booking, "quote": quote,
                                   "nature_label": Reservation.Type(booking["reservation_type"]).label,
                                   "duration_label": _duration_label(booking["end"] - booking["start"])})
                # Step 2: confirmed by the client – rules are checked again inside a transaction.
                reservation = create_reservation(client=request.user, **booking)
            except ValidationError as exc:
                for msg in exc.messages:
                    form.add_error(None, msg)
            else:
                messages.success(request, f"Réservation confirmée pour la salle « {reservation.room} ». Montant : {reservation.price} DT.")
                return redirect("reservations:detail", pk=reservation.pk)
    else:
        form = ReservationForm(initial=initial_from_query(request.GET))
    return render(request, "reservations/reservation_form.html", {"form": form, "rooms_json": _rooms_json()})


def _now_left(day):
    """Position (%) of the current time on the 08:00–22:00 timeline, or None if not today / out of hours."""
    if day != timezone.localdate():
        return None
    now = timezone.localtime()
    minutes = (now.hour - DAY_START) * 60 + now.minute
    span = (DAY_END - DAY_START) * 60
    return round(100 * minutes / span, 2) if 0 <= minutes <= span else None


def _duration_label(delta):
    minutes = int(delta.total_seconds() // 60)
    return f"{minutes // 60} h {minutes % 60:02d}" if minutes % 60 else f"{minutes // 60} h"


def _rooms_json():
    """Room facts for the live summary of the booking page (rules are enforced server-side anyway)."""
    from rooms.models import Room

    return [{
        "id": r.pk, "name": r.name, "type": r.get_room_type_display(), "room_type": r.room_type,
        "capacity": r.capacity, "max_h": r.max_duration_hours, "buffer": r.buffer_minutes,
        "hourly": str(r.hourly_price), "daily": str(r.daily_price),
        "equipment": [e.name for e in r.equipment.all()],
        "natures": [t for t, kinds in Reservation.COMPATIBLE_ROOMS.items() if r.room_type in kinds],
    } for r in Room.objects.filter(is_active=True).prefetch_related("equipment")]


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
        "now_left": _now_left(day),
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
