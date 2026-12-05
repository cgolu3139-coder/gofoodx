from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import get_object_or_404, redirect, render

from orders.models import Order
from .models import DeliveryPersonnel


def _delivery_profile_or_none(user):
    try:
        return user.delivery_profile
    except ObjectDoesNotExist:
        return None


@login_required
def dashboard(request):
    profile = _delivery_profile_or_none(request.user)
    if profile is None:
        messages.error(request, "You don't have a delivery staff profile. Ask an admin to set one up for you.")
        return redirect('menu:menu_list')

    available_orders = Order.objects.filter(
        status='ready', assigned_delivery__isnull=True,
    ).order_by('created_at')

    my_deliveries = Order.objects.filter(
        assigned_delivery=profile, status='out_for_delivery',
    ).order_by('created_at')

    completed_today = Order.objects.filter(
        assigned_delivery=profile, status='delivered',
    ).order_by('-updated_at')[:10]

    return render(request, 'delivery/dashboard.html', {
        'profile': profile,
        'available_orders': available_orders,
        'my_deliveries': my_deliveries,
        'completed_today': completed_today,
    })


@login_required
def accept_order(request, order_id):
    profile = _delivery_profile_or_none(request.user)
    if profile is None:
        messages.error(request, "You don't have a delivery staff profile.")
        return redirect('menu:menu_list')

    order = get_object_or_404(Order, pk=order_id, status='ready', assigned_delivery__isnull=True)
    order.assigned_delivery = profile
    order.status = 'out_for_delivery'
    order.save(update_fields=['assigned_delivery', 'status', 'updated_at'])
    messages.success(request, f"Order {order.order_number} accepted — head out for delivery!")
    return redirect('delivery:dashboard')


@login_required
def mark_delivered(request, order_id):
    profile = _delivery_profile_or_none(request.user)
    if profile is None:
        messages.error(request, "You don't have a delivery staff profile.")
        return redirect('menu:menu_list')

    order = get_object_or_404(Order, pk=order_id, assigned_delivery=profile, status='out_for_delivery')
    order.status = 'delivered'
    if order.payment_method == 'cash':
        order.payment_status = 'paid'
    order.save(update_fields=['status', 'payment_status', 'updated_at'])
    messages.success(request, f"Order {order.order_number} marked as delivered. Nice work!")
    return redirect('delivery:dashboard')
