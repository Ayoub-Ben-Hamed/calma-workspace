from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("receipt_number", "reservation", "amount", "method", "paid_at", "cashier")
    list_filter = ("method",)
