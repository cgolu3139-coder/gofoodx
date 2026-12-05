from django.db.models import Avg, Count
from django.shortcuts import render, get_object_or_404
from .models import Category, MenuItem


def menu_list(request):
    """Public menu listing, filterable by category and searchable by name."""
    items = MenuItem.objects.filter(is_available=True).select_related('category').annotate(
        avg_rating=Avg('reviews__rating'), review_count=Count('reviews'),
    )
    categories = Category.objects.all()

    category_slug = request.GET.get('category')
    query = request.GET.get('q')

    if category_slug:
        items = items.filter(category__slug=category_slug)

    if query:
        items = items.filter(name__icontains=query)

    context = {
        'items': items,
        'categories': categories,
        'active_category': category_slug,
        'query': query or '',
    }
    return render(request, 'menu/menu_list.html', context)


def menu_detail(request, pk):
    item = get_object_or_404(
        MenuItem.objects.annotate(avg_rating=Avg('reviews__rating'), review_count=Count('reviews')),
        pk=pk, is_available=True,
    )
    reviews = item.reviews.select_related('user').all()

    can_review = False
    if request.user.is_authenticated:
        from orders.models import OrderItem
        can_review = OrderItem.objects.filter(
            order__user=request.user, order__status='delivered', menu_item=item,
        ).exists()

    already_reviewed = None
    if request.user.is_authenticated:
        already_reviewed = item.reviews.filter(user=request.user).first()

    return render(request, 'menu/menu_detail.html', {
        'item': item,
        'reviews': reviews,
        'can_review': can_review,
        'already_reviewed': already_reviewed,
    })
