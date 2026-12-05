from django.urls import path
from . import views

app_name = 'delivery'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('accept/<int:order_id>/', views.accept_order, name='accept_order'),
    path('delivered/<int:order_id>/', views.mark_delivered, name='mark_delivered'),
]
