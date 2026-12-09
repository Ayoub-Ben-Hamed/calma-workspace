from django import forms

from .models import Payment


class PaymentForm(forms.Form):
    method = forms.ChoiceField(label="Mode de paiement", choices=Payment.Method.choices, widget=forms.RadioSelect)
