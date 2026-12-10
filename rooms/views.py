from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User

from .forms import AvailabilitySearchForm, RoomForm
from .models import Room
from .services import available_rooms, make_slot

manager_only = role_required(User.Role.MANAGER)


@manager_only
def room_list(request):
    """US4 – the manager lists the rooms of the centre."""
    rooms = Room.objects.prefetch_related("equipment")
    return render(request, "rooms/room_list.html", {"rooms": rooms})


def room_detail(request, pk):
    """US6 – the room sheet shows its rules and its prices."""
    room = get_object_or_404(Room.objects.prefetch_related("equipment"), pk=pk)
    return render(request, "rooms/room_detail.html", {"room": room})


@manager_only
def room_create(request):
    """US4 – the manager creates a room."""
    form = RoomForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        room = form.save()
        messages.success(request, f"Salle « {room} » créée.")
        return redirect("rooms:list")
    return render(request, "rooms/room_form.html", {"form": form, "title": "Nouvelle salle"})


@manager_only
def room_update(request, pk):
    """US5 – the manager edits a room."""
    room = get_object_or_404(Room, pk=pk)
    form = RoomForm(request.POST or None, instance=room)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Salle « {room} » modifiée.")
        return redirect("rooms:list")
    return render(request, "rooms/room_form.html", {"form": form, "title": f"Modifier « {room} »"})


@manager_only
@require_POST
def room_toggle(request, pk):
    """US5 – the manager activates or deactivates a room."""
    room = get_object_or_404(Room, pk=pk)
    room.is_active = not room.is_active
    room.save(update_fields=["is_active"])
    state = "activée" if room.is_active else "désactivée"
    messages.info(request, f"Salle « {room} » {state}.")
    return redirect("rooms:list")


def suggested_nature(room, persons):
    """Pre-select a booking nature that fits the room type and the group size."""
    from reservations.models import Reservation

    T = Reservation.Type
    if persons == 1 and room.room_type in Reservation.COMPATIBLE_ROOMS[T.INDIVIDUAL_REVISION]:
        return T.INDIVIDUAL_REVISION
    return {Room.Type.GROUP: T.GROUP_REVISION, Room.Type.MEETING: T.MEETING,
            Room.Type.TRAINING: T.GROUP_TRAINING}.get(room.room_type, T.INDIVIDUAL_REVISION)


def search(request):
    """US7 – search the rooms available for a date, a slot and a number of persons."""
    form = AvailabilitySearchForm(request.GET or None)
    results, slot = None, None
    if form.is_bound and form.is_valid():
        d = form.cleaned_data
        start, end = make_slot(d["date"], d["start_time"], d["end_time"])
        results = list(available_rooms(start, end, d["persons"]))
        for room in results:
            room.suggested_type = suggested_nature(room, d["persons"])
        slot = {"start": start, "end": end, "persons": d["persons"], "hours": (end - start).total_seconds() / 3600}
    return render(request, "rooms/search.html", {"form": form, "results": results, "slot": slot})
