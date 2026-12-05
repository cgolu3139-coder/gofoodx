from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('menu_item', 'item_name', 'quantity', 'price', 'special_instructions')
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number', 'user', 'status', 'assigned_delivery', 'payment_method',
        'payment_status', 'total_price', 'created_at',
    )
    list_filter = ('status', 'payment_method', 'payment_status')
    search_fields = ('order_number', 'user__username', 'user__email')
    list_editable = ('status',)
    autocomplete_fields = ('assigned_delivery',)
    readonly_fields = ('order_number', 'subtotal', 'tax', 'delivery_fee', 'coupon', 'discount_amount', 'total_price', 'created_at', 'updated_at')
    inlines = [OrderItemInline]
