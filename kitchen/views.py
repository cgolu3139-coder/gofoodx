from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import get_object_or_404, redirect, render

from orders.models import Order


def _kitchen_profile_or_none(user):
    try:
        return user.kitchen_profile
    except ObjectDoesNotExist:
        return None


@login_required
def dashboard(request):
    profile = _kitchen_profile_or_none(request.user)
    if profile is None:
        messages.error(request, "You don't have kitchen staff access. Ask an admin to set it up for you.")
        return redirect('menu:menu_list')

    new_orders = Order.objects.filter(status='received').order_by('created_at')
    preparing_orders = Order.objects.filter(status='preparing').order_by('created_at')
    ready_orders = Order.objects.filter(status='ready').order_by('created_at')

    return render(request, 'kitchen/dashboard.html', {
        'new_orders': new_orders,
        'preparing_orders': preparing_orders,
        'ready_orders': ready_orders,
    })


@login_required
def start_preparing(request, order_id):
    profile = _kitchen_profile_or_none(request.user)
    if profile is None:
        messages.error(request, "You don't have kitchen staff access.")
        return redirect('menu:menu_list')

    order = get_object_or_404(Order, pk=order_id, status='received')
    order.status = 'preparing'
    order.save(update_fields=['status', 'updated_at'])
    messages.success(request, f"Order {order.order_number} moved to Preparing.")
    return redirect('kitchen:dashboard')


@login_required
def mark_ready(request, order_id):
    profile = _kitchen_profile_or_none(request.user)
    if profile is None:
        messages.error(request, "You don't have kitchen staff access.")
        return redirect('menu:menu_list')

    order = get_object_or_404(Order, pk=order_id, status='preparing')
    order.status = 'ready'
    order.save(update_fields=['status', 'updated_at'])
    messages.success(request, f"Order {order.order_number} marked Ready for pickup.")
    return redirect('kitchen:dashboard')
