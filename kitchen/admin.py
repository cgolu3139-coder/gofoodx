from django.contrib import admin
from .models import KitchenStaff


@admin.register(KitchenStaff)
class KitchenStaffAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_active_staff', 'created_at')
    list_filter = ('is_active_staff',)
    search_fields = ('user__username', 'user__first_name')
    autocomplete_fields = ('user',)
