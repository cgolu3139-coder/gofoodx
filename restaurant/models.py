from django.db import models
from django.utils import timezone


class RestaurantInfo(models.Model):
    """
    A single-row model holding your business's public info (name, address,
    hours, contact details). Manage it from /admin/ — only one row is needed.
    """
    name = models.CharField(max_length=150, default="GoFoodX")
    tagline = models.CharField(max_length=255, blank=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    opens_at = models.TimeField(default="10:00")
    closes_at = models.TimeField(default="23:00")
    logo = models.ImageField(upload_to='restaurant/', blank=True, null=True)

    class Meta:
        verbose_name = "Restaurant Info"
        verbose_name_plural = "Restaurant Info"

    def __str__(self):
        return self.name

    def is_open_now(self):
        now = timezone.localtime().time()
        if self.opens_at <= self.closes_at:
            return self.opens_at <= now <= self.closes_at
        # Handles overnight hours, e.g. opens 18:00, closes 02:00
        return now >= self.opens_at or now <= self.closes_at
