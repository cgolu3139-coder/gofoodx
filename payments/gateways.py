"""
Thin wrappers around the real Stripe / Razorpay SDKs.

Both gateways need real API keys set in your .env file (see .env.example).
Nothing here is mocked — these functions make genuine calls to the
gateway's API, so an order will only be marked as paid once the gateway
actually confirms the payment.
"""
from django.conf import settings
from django.urls import reverse


def _absolute_url(request, url_name, *args):
    path = reverse(url_name, args=args)
    return request.build_absolute_uri(path)


# ---------------------------------------------------------------------------
# Stripe
# ---------------------------------------------------------------------------
def create_stripe_checkout_session(request, order):
    import stripe
    stripe.api_key = settings.STRIPE_SECRET_KEY

    success_url = _absolute_url(request, 'payments:stripe_success') + \
        '?session_id={CHECKOUT_SESSION_ID}&order_id=' + str(order.pk)
    cancel_url = _absolute_url(request, 'payments:payment_cancelled', order.pk)

    session = stripe.checkout.Session.create(
        mode='payment',
        payment_method_types=['card'],
        line_items=[{
            'price_data': {
                'currency': 'inr',
                'product_data': {'name': f"GoFoodX Order {order.order_number}"},
                # Stripe expects the smallest currency unit (paise for INR).
                'unit_amount': int(order.total_price * 100),
            },
            'quantity': 1,
        }],
        customer_email=order.user.email or None,
        metadata={'order_id': str(order.pk), 'order_number': order.order_number},
        success_url=success_url,
        cancel_url=cancel_url,
    )
    return session


def retrieve_stripe_session(session_id):
    import stripe
    stripe.api_key = settings.STRIPE_SECRET_KEY
    return stripe.checkout.Session.retrieve(session_id)


def construct_stripe_event(payload, sig_header):
    """Used by the webhook view to verify the request really came from Stripe."""
    import stripe
    return stripe.Webhook.construct_event(payload, sig_header, settings.STRIPE_WEBHOOK_SECRET)


def refund_stripe_payment(payment_intent_id):
    import stripe
    stripe.api_key = settings.STRIPE_SECRET_KEY
    return stripe.Refund.create(payment_intent=payment_intent_id)


# ---------------------------------------------------------------------------
# Razorpay
# ---------------------------------------------------------------------------
def get_razorpay_client():
    import razorpay
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def create_razorpay_order(order):
    client = get_razorpay_client()
    # Razorpay also expects the smallest currency unit (paise).
    razorpay_order = client.order.create({
        'amount': int(order.total_price * 100),
        'currency': 'INR',
        'receipt': order.order_number,
        'notes': {'order_id': str(order.pk)},
    })
    return razorpay_order


def verify_razorpay_signature(razorpay_order_id, razorpay_payment_id, razorpay_signature):
    client = get_razorpay_client()
    try:
        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature,
        })
        return True
    except Exception:
        return False


def refund_razorpay_payment(payment_id):
    client = get_razorpay_client()
    return client.payment.refund(payment_id, {})
