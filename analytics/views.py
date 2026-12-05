from datetime import timedelta

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, F, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import render
from django.utils import timezone

from orders.models import Order, OrderItem
from promotions.models import Coupon


@staff_member_required
def dashboard(request):
    all_orders = Order.objects.all()
    paid_orders = Order.objects.filter(payment_status='paid')

    total_revenue = paid_orders.aggregate(total=Sum('total_price'))['total'] or 0
    total_orders = all_orders.count()
    total_customers = Order.objects.values('user').distinct().count()

    orders_by_status = list(
        all_orders.values('status').annotate(count=Count('id')).order_by('-count')
    )
    status_labels = dict(Order.STATUS_CHOICES)
    for row in orders_by_status:
        row['label'] = status_labels.get(row['status'], row['status'])

    top_items = list(
        OrderItem.objects.values('item_name')
        .annotate(qty=Sum('quantity'), revenue=Sum(F('price') * F('quantity')))
        .order_by('-qty')[:5]
    )
    max_qty = max((i['qty'] for i in top_items), default=1) or 1

    since = timezone.now() - timedelta(days=7)
    daily_revenue = list(
        paid_orders.filter(created_at__gte=since)
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(total=Sum('total_price'))
        .order_by('day')
    )
    max_daily = max((d['total'] for d in daily_revenue), default=0) or 1

    top_coupons = Coupon.objects.filter(used_count__gt=0).order_by('-used_count')[:5]

    pending_online_payments = Order.objects.filter(payment_method='online', payment_status='pending').count()

    return render(request, 'analytics/dashboard.html', {
        'total_revenue': total_revenue,
        'total_orders': total_orders,
        'total_customers': total_customers,
        'orders_by_status': orders_by_status,
        'top_items': top_items,
        'max_qty': max_qty,
        'daily_revenue': daily_revenue,
        'max_daily': max_daily,
        'top_coupons': top_coupons,
        'pending_online_payments': pending_online_payments,
    })
