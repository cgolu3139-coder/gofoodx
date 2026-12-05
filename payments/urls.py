from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('start/<int:order_id>/', views.start_payment, name='start_payment'),
    path('stripe/success/', views.stripe_success, name='stripe_success'),
    path('cancelled/<int:order_id>/', views.payment_cancelled, name='payment_cancelled'),
    path('pay-cash/<int:order_id>/', views.pay_cash_instead, name='pay_cash_instead'),
    path('razorpay/callback/', views.razorpay_callback, name='razorpay_callback'),
    path('webhook/stripe/', views.stripe_webhook, name='stripe_webhook'),
]
