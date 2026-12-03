from django import forms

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
