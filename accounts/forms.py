from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    """Public registration: a visitor can only pick one of the 4 client profiles."""

    email = forms.EmailField(label="E-mail", required=True)
    first_name = forms.CharField(label="Prénom", max_length=150, required=False)
    last_name = forms.CharField(label="Nom", max_length=150, required=False)
    role = forms.ChoiceField(
        label="Profil",
        choices=[(r.value, r.label) for r in User.CLIENT_ROLES],
        widget=forms.RadioSelect,
        initial=User.Role.STUDENT,
    )

    birth_date = forms.DateField(label="Date de naissance", required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    parent_name = forms.CharField(label="Nom du parent (élève mineur)", max_length=150, required=False)
    parent_phone = forms.CharField(label="Téléphone du parent (élève mineur)", max_length=20, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email", "phone", "role",
                  "birth_date", "parent_name", "parent_phone")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Cette adresse e-mail est déjà utilisée.")
        return email

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("role") == User.Role.PUPIL:
            if not cleaned.get("birth_date"):
                self.add_error("birth_date", "La date de naissance est obligatoire pour un élève.")
            else:
                probe = User(role=User.Role.PUPIL, birth_date=cleaned["birth_date"])
                if probe.is_minor:
                    for f in ("parent_name", "parent_phone"):
                        if not cleaned.get(f):
                            self.add_error(f, "Obligatoire pour un élève mineur.")
        return cleaned


class StaffCreationForm(UserCreationForm):
    """US3 – used by the manager to create the staff accounts."""

    email = forms.EmailField(label="E-mail", required=True)
    role = forms.ChoiceField(label="Rôle", choices=[(r.value, r.label) for r in User.STAFF_ROLES])

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email", "phone", "role")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Cette adresse e-mail est déjà utilisée.")
        return email
