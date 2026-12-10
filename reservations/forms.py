from django import forms
from django.utils import timezone

from rooms.models import Room
from rooms.services import make_slot

from .models import Reservation


class ReservationForm(forms.Form):
    """US8 – booking form: room, nature, slot, number of persons and participants."""

    room = forms.ModelChoiceField(label="Salle", queryset=Room.objects.filter(is_active=True))
    reservation_type = forms.ChoiceField(label="Nature de la réservation", choices=Reservation.Type.choices,
                                         widget=forms.RadioSelect)
    date = forms.DateField(label="Date", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    start_time = forms.TimeField(label="Heure de début", widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    end_time = forms.TimeField(label="Heure de fin", widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    persons = forms.IntegerField(label="Nombre de personnes", min_value=1, initial=1)
    participants = forms.CharField(
        label="Participants (groupe)", required=False,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Un nom par ligne"}),
    )

    def clean(self):
        cleaned = super().clean()
        day, start, end = cleaned.get("date"), cleaned.get("start_time"), cleaned.get("end_time")
        if day and start and end:
            if end <= start:
                raise forms.ValidationError("L'heure de fin doit être après l'heure de début.")
            cleaned["start"], cleaned["end"] = make_slot(day, start, end)
        return cleaned

    @property
    def booking_kwargs(self):
        d = self.cleaned_data
        return {"room": d["room"], "start": d["start"], "end": d["end"], "persons": d["persons"],
                "reservation_type": d["reservation_type"], "participants": d.get("participants", "")}


def initial_from_query(params):
    """Prefill the booking form from the search page link."""
    keys = ("room", "date", "start_time", "end_time", "persons", "reservation_type")
    initial = {k: params[k] for k in keys if params.get(k)}
    initial.setdefault("date", timezone.localdate())
    return initial
