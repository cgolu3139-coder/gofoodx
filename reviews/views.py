from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from menu.models import MenuItem
from orders.models import OrderItem
from .models import Review


@login_required
@require_POST
def submit_review(request, item_id):
    item = get_object_or_404(MenuItem, pk=item_id)

    has_ordered = OrderItem.objects.filter(
        order__user=request.user, order__status='delivered', menu_item=item,
    ).exists()

    if not has_ordered:
        messages.error(request, "You can only review dishes from orders that have been delivered to you.")
        return redirect('menu:menu_detail', item.pk)

    try:
        rating = int(request.POST.get('rating', 0))
    except ValueError:
        rating = 0

    comment = request.POST.get('comment', '').strip()

    if rating < 1 or rating > 5:
        messages.error(request, "Please choose a rating between 1 and 5 stars.")
        return redirect('menu:menu_detail', item.pk)

    Review.objects.update_or_create(
        user=request.user, menu_item=item,
        defaults={'rating': rating, 'comment': comment},
    )
    messages.success(request, "Thanks for your review!")
    return redirect('menu:menu_detail', item.pk)
