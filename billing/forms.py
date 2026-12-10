from django import forms

from .models import Payment


class PaymentForm(forms.Form):
    method = forms.ChoiceField(label="Mode de paiement", choices=Payment.Method.choices, widget=forms.RadioSelect)


class SubscriptionForm(forms.Form):
    client = forms.ModelChoiceField(label="Client", queryset=None)
    method = forms.ChoiceField(label="Mode de paiement", choices=Payment.Method.choices)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from accounts.models import User
        self.fields["client"].queryset = User.objects.filter(role__in=User.CLIENT_ROLES).order_by("last_name", "username")
        self.fields["client"].empty_label = "Choisir un client…"
