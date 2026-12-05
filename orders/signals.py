from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from .models import Order
from .emails import send_order_confirmation_email, send_order_status_email


@receiver(pre_save, sender=Order)
def _cache_previous_status(sender, instance, **kwargs):
    """Stash the pre-save status on the instance so post_save can tell if it changed."""
    if instance.pk:
        try:
            instance._previous_status = Order.objects.get(pk=instance.pk).status
        except Order.DoesNotExist:
            instance._previous_status = None
    else:
        instance._previous_status = None


@receiver(post_save, sender=Order)
def _notify_on_change(sender, instance, created, **kwargs):
    if created:
        send_order_confirmation_email(instance)
        return

    previous_status = getattr(instance, '_previous_status', None)
    if previous_status is not None and previous_status != instance.status:
        send_order_status_email(instance)
