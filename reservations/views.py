from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import client_required

from .forms import ReservationForm, initial_from_query
from .models import Reservation
from .services import create_reservation


@client_required
def reservation_create(request):
    """US8 – a client books a room, alone or in a group."""
    if request.method == "POST":
        form = ReservationForm(request.POST)
        if form.is_valid():
            try:
                reservation = create_reservation(client=request.user, **form.booking_kwargs)
            except ValidationError as exc:
                for msg in exc.messages:
                    form.add_error(None, msg)
            else:
                messages.success(request, f"Réservation confirmée pour la salle « {reservation.room} ».")
                return redirect("reservations:detail", pk=reservation.pk)
    else:
        form = ReservationForm(initial=initial_from_query(request.GET))
    return render(request, "reservations/reservation_form.html", {"form": form})


@client_required
def reservation_detail(request, pk):
    """The client sees the reservation they just made."""
    reservation = get_object_or_404(Reservation.objects.select_related("room"), pk=pk, client=request.user)
    return render(request, "reservations/reservation_detail.html", {"r": reservation})
