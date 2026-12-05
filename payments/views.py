import json
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt

from cart.models import Cart
from orders.models import Order
from .models import Payment
from . import gateways

logger = logging.getLogger(__name__)


def _mark_order_paid(order, gateway, transaction_id, response_data):
    order.payment_status = 'paid'
    order.save(update_fields=['payment_status', 'updated_at'])

    Payment.objects.update_or_create(
        order=order,
        defaults={
            'transaction_id': transaction_id,
            'gateway': gateway,
            'amount': order.total_price,
            'status': 'success',
            'response_data': response_data,
        },
    )

    # The cart is only cleared once the gateway has actually confirmed payment.
    user_cart = Cart.objects.filter(user=order.user).first()
    if user_cart:
        user_cart.items.all().delete()


@login_required
def start_payment(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user, payment_method='online')

    if order.payment_status == 'paid':
        messages.info(request, "This order has already been paid for.")
        return redirect('orders:order_detail', order_number=order.order_number)

    if not settings.STRIPE_SECRET_KEY and not settings.RAZORPAY_KEY_ID:
        messages.error(
            request,
            "No payment gateway is configured yet. Add STRIPE_SECRET_KEY or "
            "RAZORPAY_KEY_ID/SECRET to your .env file, or choose Cash on Delivery.",
        )
        return redirect('orders:order_detail', order_number=order.order_number)

    if settings.PAYMENT_GATEWAY == 'razorpay':
        razorpay_order = gateways.create_razorpay_order(order)
        return render(request, 'payments/razorpay_checkout.html', {
            'order': order,
            'razorpay_key_id': settings.RAZORPAY_KEY_ID,
            'razorpay_order_id': razorpay_order['id'],
            'amount_paise': int(order.total_price * 100),
        })

    # Default: Stripe
    session = gateways.create_stripe_checkout_session(request, order)
    return redirect(session.url, permanent=False)


@login_required
def stripe_success(request):
    session_id = request.GET.get('session_id')
    order_id = request.GET.get('order_id')
    order = get_object_or_404(Order, pk=order_id, user=request.user)

    if not session_id:
        return HttpResponseBadRequest("Missing session_id")

    session = gateways.retrieve_stripe_session(session_id)

    if session.payment_status == 'paid':
        _mark_order_paid(
            order,
            gateway='stripe',
            transaction_id=session.payment_intent or session.id,
            response_data={'session_id': session.id, 'payment_status': session.payment_status},
        )
        messages.success(request, f"Payment received — order {order.order_number} is confirmed!")
    else:
        messages.error(request, "Payment was not completed. Please try again.")

    return redirect('orders:order_detail', order_number=order.order_number)


@login_required
def payment_cancelled(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    return render(request, 'payments/payment_cancelled.html', {'order': order})


@login_required
def pay_cash_instead(request, order_id):
    """Let a customer switch an unpaid online order to Cash on Delivery."""
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    if order.payment_status != 'paid':
        order.payment_method = 'cash'
        order.save(update_fields=['payment_method', 'updated_at'])
        user_cart = Cart.objects.filter(user=request.user).first()
        if user_cart:
            user_cart.items.all().delete()
        messages.success(request, "Switched to Cash on Delivery. Your order is confirmed.")
    return redirect('orders:order_detail', order_number=order.order_number)


@login_required
def razorpay_callback(request):
    if request.method != 'POST':
        return HttpResponseBadRequest("POST required")

    order_id = request.POST.get('order_id')
    razorpay_order_id = request.POST.get('razorpay_order_id')
    razorpay_payment_id = request.POST.get('razorpay_payment_id')
    razorpay_signature = request.POST.get('razorpay_signature')

    order = get_object_or_404(Order, pk=order_id, user=request.user)

    valid = gateways.verify_razorpay_signature(
        razorpay_order_id, razorpay_payment_id, razorpay_signature
    )

    if valid:
        _mark_order_paid(
            order,
            gateway='razorpay',
            transaction_id=razorpay_payment_id,
            response_data={
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
            },
        )
        messages.success(request, f"Payment received — order {order.order_number} is confirmed!")
    else:
        messages.error(request, "Payment verification failed. Please try again.")
        return redirect('payments:payment_cancelled', order_id=order.pk)

    return redirect('orders:order_detail', order_number=order.order_number)


@csrf_exempt
def stripe_webhook(request):
    """
    Optional but recommended: Stripe calls this server-to-server, independent
    of whether the customer's browser makes it back to stripe_success. Point
    your Stripe dashboard webhook at POST /payments/webhook/stripe/.
    """
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')

    try:
        event = gateways.construct_stripe_event(payload, sig_header)
    except (ValueError, Exception) as exc:  # noqa: BLE001 - log and reject
        logger.warning("Stripe webhook verification failed: %s", exc)
        return HttpResponseBadRequest("Invalid signature")

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        order_id = session.get('metadata', {}).get('order_id')
        if order_id:
            try:
                order = Order.objects.get(pk=order_id)
                if order.payment_status != 'paid':
                    _mark_order_paid(
                        order,
                        gateway='stripe',
                        transaction_id=session.get('payment_intent') or session.get('id'),
                        response_data=json.loads(json.dumps(session, default=str)),
                    )
            except Order.DoesNotExist:
                logger.warning("Stripe webhook: order %s not found", order_id)

    return HttpResponse(status=200)
