import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_order_confirmation_email(order):
    if not order.user.email:
        return
    try:
        send_mail(
            subject=f"GoFoodX — Order {order.order_number} confirmed",
            message=(
                f"Hi {order.user.first_name or order.user.username},\n\n"
                f"Your order {order.order_number} has been placed.\n"
                f"Total: \u20b9{order.total_price}\n"
                f"Delivery address: {order.delivery_address}\n\n"
                f"Track it here: {settings.SITE_BASE_URL}/orders/{order.order_number}/\n\n"
                f"Thanks for ordering with GoFoodX!"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.user.email],
            fail_silently=True,
        )
    except Exception:
        logger.exception("Failed to send order confirmation email for %s", order.order_number)


def send_order_status_email(order):
    if not order.user.email:
        return
    try:
        send_mail(
            subject=f"GoFoodX — Order {order.order_number} is now {order.get_status_display()}",
            message=(
                f"Hi {order.user.first_name or order.user.username},\n\n"
                f"Your order {order.order_number} status has been updated to: {order.get_status_display()}.\n\n"
                f"Track it here: {settings.SITE_BASE_URL}/orders/{order.order_number}/"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.user.email],
            fail_silently=True,
        )
    except Exception:
        logger.exception("Failed to send status-update email for %s", order.order_number)
