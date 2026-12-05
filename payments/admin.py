from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('transaction_id', 'order', 'gateway', 'amount', 'status', 'created_at')
    list_filter = ('gateway', 'status')
    search_fields = ('transaction_id', 'order__order_number')
    readonly_fields = ('order', 'transaction_id', 'gateway', 'amount', 'status', 'response_data', 'created_at')
