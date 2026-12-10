from datetime import timedelta

from django.db.models import Count, Max, Min, Sum
from django.shortcuts import render
from django.utils import timezone

from accounts.models import User
from rooms.forms import AvailabilitySearchForm
from rooms.models import Room


def home(request):
    """Landing page for visitors; a role-specific overview for logged-in users."""
    user = request.user
    ctx = {"search_form": AvailabilitySearchForm(initial={"date": timezone.localdate() + timedelta(days=1),
                                                           "start_time": "14:00", "end_time": "16:00", "persons": 1})}
    room_types = (Room.objects.filter(is_active=True).values("room_type")
                  .annotate(n=Count("id"), cap=Max("capacity"), price=Min("hourly_price")).order_by("room_type"))
    labels = dict(Room.Type.choices)
    ctx["room_types"] = [dict(rt, label=labels[rt["room_type"]]) for rt in room_types]

    if user.is_authenticated:
        from billing.models import Payment
        from billing.services import active_subscription
        from reservations.models import Reservation

        now, today = timezone.now(), timezone.localdate()
        todays = Reservation.objects.filter(status=Reservation.Status.CONFIRMED, start__date=today)
        if user.is_client:
            ctx["upcoming"] = (Reservation.objects.filter(client=user, status=Reservation.Status.CONFIRMED, end__gte=now)
                               .select_related("room").order_by("start")[:3])
            ctx["subscription"] = active_subscription(user)
        if user.is_manager:
            from reservations.dashboard import build_dashboard
            ctx["kpi"] = build_dashboard(today, today + timedelta(days=6))        # planned occupancy, next 7 days
            ctx["revenue_7d"] = build_dashboard(today - timedelta(days=6), today).revenue
            ctx["rooms_active"] = Room.objects.filter(is_active=True).count()
        if user.is_front_desk or user.is_manager:
            ctx["today_count"] = todays.count()
            ctx["to_arrive"] = todays.filter(checked_in_at__isnull=True, end__gte=now).count()
            ctx["pending_auth"] = sum(1 for u in User.objects.filter(role=User.Role.PUPIL) if u.needs_parental_authorization)
        if user.is_cashier or user.is_manager:
            unpaid = Reservation.objects.filter(status=Reservation.Status.CONFIRMED, payment__isnull=True, start__date__gte=today)
            ctx["unpaid_count"] = unpaid.count()
            ctx["unpaid_total"] = unpaid.aggregate(s=Sum("price"))["s"] or 0
            ctx["paid_today"] = Payment.objects.filter(paid_at__date=today).aggregate(s=Sum("amount"))["s"] or 0
    return render(request, "home.html", ctx)
