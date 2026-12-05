import uuid
from django.conf import settings
from django.db import models
from menu.models import MenuItem


class Order(models.Model):
    STATUS_CHOICES = [
        ('received', 'Received'),
        ('preparing', 'Preparing'),
        ('ready', 'Ready'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]
    PAYMENT_METHOD_CHOICES = [
        ('cash', 'Cash on Delivery'),
        ('online', 'Pay Online'),
    ]
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    order_number = models.CharField(max_length=20, unique=True, editable=False)
    delivery_address = models.TextField()
    delivery_instructions = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='received')

    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    coupon = models.ForeignKey(
        'promotions.Coupon', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders',
    )
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHOD_CHOICES, default='cash')
    payment_status = models.CharField(max_length=10, choices=PAYMENT_STATUS_CHOICES, default='pending')

    estimated_delivery_time = models.DateTimeField(null=True, blank=True)
    assigned_delivery = models.ForeignKey(
        'delivery.DeliveryPersonnel', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='deliveries',
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.order_number

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"FH{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    @property
    def status_steps(self):
        """Ordered list of (key, label, is_complete, is_current) for the tracking timeline."""
        flow = ['received', 'preparing', 'ready', 'out_for_delivery', 'delivered']
        if self.status == 'cancelled':
            return [('cancelled', 'Cancelled', True, True)]
        current_index = flow.index(self.status) if self.status in flow else 0
        steps = []
        for i, key in enumerate(flow):
            label = dict(self.STATUS_CHOICES)[key]
            steps.append((key, label, i <= current_index, i == current_index))
        return steps


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.SET_NULL, null=True)
    item_name = models.CharField(max_length=150)  # snapshot in case menu item changes/deleted later
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=8, decimal_places=2)  # snapshot at order time
    special_instructions = models.TextField(blank=True)

    def __str__(self):
        return f"{self.quantity} x {self.item_name}"

    @property
    def line_total(self):
        return self.price * self.quantity
