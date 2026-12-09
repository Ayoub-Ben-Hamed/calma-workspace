from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import role_required
from accounts.models import User
from reservations.models import Reservation

from .forms import PaymentForm
from .models import Payment
from .receipt_pdf import render_receipt
from .services import record_payment

cashier_only = role_required(User.Role.CASHIER, User.Role.MANAGER)


@cashier_only
def to_collect(request):
    """Confirmed, unpaid reservations from today on (or matching a client search)."""
    q = request.GET.get("q", "").strip()
    unpaid = (Reservation.objects.filter(status=Reservation.Status.CONFIRMED, payment__isnull=True)
              .select_related("room", "client").order_by("start"))
    if q:
        unpaid = unpaid.filter(Q(client__username__icontains=q) | Q(client__first_name__icontains=q)
                               | Q(client__last_name__icontains=q))
    else:
        unpaid = unpaid.filter(start__date__gte=timezone.localdate())
    recent = Payment.objects.select_related("reservation__room", "reservation__client")[:10]
    return render(request, "billing/to_collect.html", {"unpaid": unpaid, "recent": recent, "q": q})


@cashier_only
def collect(request, pk):
    reservation = get_object_or_404(Reservation.objects.select_related("room", "client"), pk=pk)
    if hasattr(reservation, "payment"):
        messages.info(request, "Cette réservation est déjà payée.")
        return redirect("billing:receipt", pk=reservation.payment.pk)
    form = PaymentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            payment = record_payment(reservation=reservation, method=form.cleaned_data["method"], cashier=request.user)
        except ValidationError as exc:
            for msg in exc.messages:
                form.add_error(None, msg)
        else:
            messages.success(request, f"Paiement enregistré : reçu {payment.receipt_number}.")
            return redirect("billing:receipt", pk=payment.pk)
    return render(request, "billing/collect.html", {"r": reservation, "form": form})


def _visible_payment(request, pk):
    payment = get_object_or_404(Payment.objects.select_related("reservation__room", "reservation__client", "cashier"), pk=pk)
    user = request.user
    if user.role in (User.Role.CASHIER, User.Role.MANAGER) or user.is_superuser or payment.reservation.client_id == user.pk:
        return payment
    raise Http404


@login_required
def receipt(request, pk):
    return render(request, "billing/receipt.html", {"p": _visible_payment(request, pk)})


@login_required
def receipt_pdf(request, pk):
    payment = _visible_payment(request, pk)
    response = HttpResponse(render_receipt(payment), content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{payment.receipt_number}.pdf"'
    return response
