from django.conf import settings
from django.db import models
from menu.models import MenuItem


class Review(models.Model):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('user', 'menu_item')  # one review per customer per dish (editable, not duplicable)

    def __str__(self):
        return f"{self.user.username} rated {self.menu_item.name}: {self.rating}\u2605"

    @property
    def star_display(self):
        return '\u2b50' * self.rating
