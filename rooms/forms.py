from django import forms
from django.utils import timezone

from .models import Equipment, Room


class RoomForm(forms.ModelForm):
    """US4 / US5 / US6 – create or edit a room, its rules and its prices."""

    equipment = forms.ModelMultipleChoiceField(
        queryset=Equipment.objects.all(), required=False,
        widget=forms.CheckboxSelectMultiple, label="Équipements",
    )
    new_equipment = forms.CharField(
        label="Autres équipements", required=False,
        help_text="Séparés par des virgules, ex. : Tableau blanc, Prises USB",
    )

    class Meta:
        model = Room
        fields = ["name", "room_type", "capacity", "equipment", "description",
                  "max_duration_hours", "buffer_minutes", "hourly_price", "daily_price", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}

    def save(self, commit=True):
        room = super().save(commit=commit)
        names = [n.strip() for n in self.cleaned_data.get("new_equipment", "").split(",") if n.strip()]
        if commit and names:
            for name in names:
                equipment, _ = Equipment.objects.get_or_create(name=name)
                room.equipment.add(equipment)
        return room


class AvailabilitySearchForm(forms.Form):
    """US7 – search a room for a given day, slot and number of persons."""

    date = forms.DateField(label="Date", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    start_time = forms.TimeField(label="Heure de début", widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    end_time = forms.TimeField(label="Heure de fin", widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    persons = forms.IntegerField(label="Nombre de personnes", min_value=1, initial=1)

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_time"), cleaned.get("end_time")
        if start and end and end <= start:
            raise forms.ValidationError("L'heure de fin doit être après l'heure de début.")
        day = cleaned.get("date")
        if day and day < timezone.localdate():
            self.add_error("date", "La date ne peut pas être dans le passé.")
        return cleaned
