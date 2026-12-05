from decimal import Decimal
from django.db import models
from django.utils import timezone


class Coupon(models.Model):
    DISCOUNT_TYPE_CHOICES = [
        ('percent', 'Percentage'),
        ('flat', 'Flat Amount'),
    ]

    code = models.CharField(max_length=30, unique=True, help_text="Customers will type this at checkout (not case-sensitive).")
    description = models.CharField(max_length=255, blank=True)

    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPE_CHOICES, default='percent')
    discount_value = models.DecimalField(
        max_digits=8, decimal_places=2,
        help_text="Percent (e.g. 10 for 10%) or flat rupee amount, depending on discount type.",
    )
    max_discount = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True,
        help_text="Optional cap on discount amount — only used for percentage coupons.",
    )
    min_order_value = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField(null=True, blank=True)

    usage_limit = models.PositiveIntegerField(null=True, blank=True, help_text="Leave blank for unlimited uses.")
    used_count = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        self.code = self.code.upper().strip()
        super().save(*args, **kwargs)

    def is_valid_for(self, subtotal):
        """Returns (is_valid: bool, message: str)."""
        now = timezone.now()

        if not self.is_active:
            return False, "This coupon is no longer active."
        if self.valid_from and now < self.valid_from:
            return False, "This coupon isn't active yet."
        if self.valid_until and now > self.valid_until:
            return False, "This coupon has expired."
        if self.usage_limit is not None and self.used_count >= self.usage_limit:
            return False, "This coupon has reached its usage limit."
        if subtotal < self.min_order_value:
            return False, f"Minimum order value for this coupon is \u20b9{self.min_order_value}."

        return True, ""

    def calculate_discount(self, subtotal):
        subtotal = Decimal(subtotal)
        if self.discount_type == 'percent':
            discount = (subtotal * self.discount_value / Decimal('100')).quantize(Decimal('0.01'))
            if self.max_discount is not None:
                discount = min(discount, self.max_discount)
        else:
            discount = self.discount_value

        # Never let the discount exceed the subtotal itself.
        return min(discount, subtotal)
