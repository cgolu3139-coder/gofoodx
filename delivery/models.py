from django.conf import settings
from django.db import models


class DeliveryPersonnel(models.Model):
    """
    Links an existing User to a delivery-staff profile. Created by an admin
    from /admin/ — there's no public self-signup for this role, matching how
    real delivery staff are onboarded by the business.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='delivery_profile',
    )
    phone = models.CharField(max_length=15)
    vehicle_number = models.CharField(max_length=20, blank=True)
    is_available = models.BooleanField(default=True, help_text="Toggle off when off-duty.")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} (Delivery)"
