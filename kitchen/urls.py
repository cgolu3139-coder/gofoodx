from django.urls import path
from . import views

app_name = 'kitchen'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('start/<int:order_id>/', views.start_preparing, name='start_preparing'),
    path('ready/<int:order_id>/', views.mark_ready, name='mark_ready'),
]
