from django.conf import settings
from django.db import models


class KitchenStaff(models.Model):
    """
    Links an existing User to kitchen-staff access, similar to
    delivery.DeliveryPersonnel. Created by an admin from /admin/ — no
    public self-signup, matching how real kitchen staff are onboarded.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='kitchen_profile',
    )
    is_active_staff = models.BooleanField(default=True, help_text="Toggle off when off-duty.")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} (Kitchen)"
