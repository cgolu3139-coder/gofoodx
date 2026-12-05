from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from menu.models import MenuItem
from .models import Cart, CartItem


def _is_ajax(request):
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


@login_required
def cart_detail(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    delivery_fee = 0
    if cart.items.exists():
        from django.conf import settings
        delivery_fee = settings.DELIVERY_FEE
    total = cart.subtotal + delivery_fee
    return render(request, 'cart/cart_detail.html', {
        'cart': cart,
        'delivery_fee': delivery_fee,
        'total': total,
    })


@login_required
@require_POST
def add_to_cart(request, item_id):
    menu_item = get_object_or_404(MenuItem, pk=item_id, is_available=True)
    cart, _ = Cart.objects.get_or_create(user=request.user)

    quantity = int(request.POST.get('quantity', 1) or 1)
    special_instructions = request.POST.get('special_instructions', '').strip()

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        menu_item=menu_item,
        defaults={'quantity': quantity, 'special_instructions': special_instructions},
    )
    if not created:
        cart_item.quantity += quantity
        if special_instructions:
            cart_item.special_instructions = special_instructions
        cart_item.save()

    messages.success(request, f"Added {menu_item.name} to your cart.")
    return redirect(request.META.get('HTTP_REFERER') or 'cart:cart_detail')


@login_required
@require_POST
def update_quantity(request, item_id):
    cart_item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    action = request.POST.get('action')

    if action == 'increase':
        cart_item.quantity += 1
        cart_item.save()
    elif action == 'decrease':
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
        else:
            cart_item.delete()

    return redirect('cart:cart_detail')


@login_required
@require_POST
def remove_item(request, item_id):
    cart_item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    cart_item.delete()
    messages.info(request, "Item removed from cart.")
    return redirect('cart:cart_detail')
