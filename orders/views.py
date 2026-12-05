import logging
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from cart.models import Cart
from promotions.models import Coupon
from .models import Order, OrderItem

logger = logging.getLogger(__name__)

DELIVERY_BUFFER_MINUTES = 20  # travel time added on top of food prep time


def _get_coupon_and_discount(coupon_code, subtotal):
    """Returns (coupon_or_None, discount_amount, error_message_or_None)."""
    if not coupon_code:
        return None, Decimal('0.00'), None

    try:
        coupon = Coupon.objects.get(code__iexact=coupon_code.strip())
    except Coupon.DoesNotExist:
        return None, Decimal('0.00'), "Invalid coupon code."

    is_valid, message = coupon.is_valid_for(subtotal)
    if not is_valid:
        return None, Decimal('0.00'), message

    return coupon, coupon.calculate_discount(subtotal), None


@login_required
def checkout(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)

    if not cart.items.exists():
        messages.warning(request, "Your cart is empty — add some items before checking out.")
        return redirect('menu:menu_list')

    subtotal = cart.subtotal
    tax = (subtotal * Decimal(str(settings.TAX_RATE))).quantize(Decimal('0.01'))
    delivery_fee = Decimal(settings.DELIVERY_FEE)

    delivery_address = ''
    delivery_instructions = ''
    payment_method = 'online'
    coupon_code = ''
    coupon_error = None
    coupon = None
    discount = Decimal('0.00')

    if request.method == 'POST':
        delivery_address = request.POST.get('delivery_address', '').strip()
        delivery_instructions = request.POST.get('delivery_instructions', '').strip()
        payment_method = request.POST.get('payment_method', 'cash')
        coupon_code = request.POST.get('coupon_code', '').strip()

        coupon, discount, coupon_error = _get_coupon_and_discount(coupon_code, subtotal)
        total = subtotal + tax + delivery_fee - discount

        if 'apply_coupon' in request.POST:
            if coupon_error:
                messages.error(request, coupon_error)
            elif coupon:
                messages.success(request, f"Coupon '{coupon.code}' applied — you saved \u20b9{discount}.")

        elif 'place_order' in request.POST:
            if coupon_error:
                messages.error(request, coupon_error)
            elif not delivery_address:
                messages.error(request, "Please enter a delivery address.")
            else:
                cart_items = list(cart.items.select_related('menu_item'))
                max_prep_time = max((ci.menu_item.preparation_time for ci in cart_items), default=15)
                eta = timezone.now() + timedelta(minutes=max_prep_time + DELIVERY_BUFFER_MINUTES)

                order = Order.objects.create(
                    user=request.user,
                    delivery_address=delivery_address,
                    delivery_instructions=delivery_instructions,
                    subtotal=subtotal,
                    tax=tax,
                    delivery_fee=delivery_fee,
                    coupon=coupon,
                    discount_amount=discount,
                    total_price=total,
                    payment_method=payment_method,
                    payment_status='pending',
                    estimated_delivery_time=eta,
                )

                for cart_item in cart_items:
                    OrderItem.objects.create(
                        order=order,
                        menu_item=cart_item.menu_item,
                        item_name=cart_item.menu_item.name,
                        quantity=cart_item.quantity,
                        price=cart_item.menu_item.price,
                        special_instructions=cart_item.special_instructions,
                    )

                if coupon:
                    coupon.used_count += 1
                    coupon.save(update_fields=['used_count'])

                if payment_method == 'online':
                    return redirect('payments:start_payment', order_id=order.pk)

                cart.items.all().delete()
                messages.success(request, f"Order {order.order_number} placed! Pay cash on delivery.")
                return redirect('orders:order_detail', order_number=order.order_number)
    else:
        delivery_address = request.user.profile.default_address

    total = subtotal + tax + delivery_fee - discount

    return render(request, 'orders/checkout.html', {
        'cart': cart,
        'subtotal': subtotal,
        'tax': tax,
        'delivery_fee': delivery_fee,
        'coupon_code': coupon_code,
        'coupon': coupon,
        'coupon_error': coupon_error,
        'discount': discount,
        'total': total,
        'delivery_address': delivery_address,
        'delivery_instructions': delivery_instructions,
        'payment_method': payment_method,
    })


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, 'orders/order_history.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'orders/order_detail.html', {'order': order})


@login_required
def cancel_order(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)

    if order.status != 'received':
        messages.error(request, "This order can no longer be cancelled — the kitchen has already started preparing it.")
        return redirect('orders:order_detail', order_number=order.order_number)

    if order.payment_status == 'paid' and hasattr(order, 'payment'):
        from payments import gateways
        try:
            if order.payment.gateway == 'stripe':
                gateways.refund_stripe_payment(order.payment.transaction_id)
            elif order.payment.gateway == 'razorpay':
                gateways.refund_razorpay_payment(order.payment.transaction_id)
            order.payment_status = 'refunded'
            messages.success(request, f"Order {order.order_number} cancelled and refunded.")
        except Exception:
            logger.exception("Refund failed for order %s", order.order_number)
            messages.warning(
                request,
                f"Order {order.order_number} cancelled, but the automatic refund failed — "
                "our team will process it manually.",
            )
    else:
        messages.success(request, f"Order {order.order_number} cancelled.")

    order.status = 'cancelled'
    order.save()
    return redirect('orders:order_detail', order_number=order.order_number)
