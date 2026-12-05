from django.contrib import admin
from .models import DeliveryPersonnel


@admin.register(DeliveryPersonnel)
class DeliveryPersonnelAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'vehicle_number', 'is_available')
    list_filter = ('is_available',)
    search_fields = ('user__username', 'user__first_name', 'phone')
    autocomplete_fields = ('user',)
