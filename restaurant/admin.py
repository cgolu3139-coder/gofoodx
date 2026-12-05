from django.contrib import admin
from .models import RestaurantInfo


@admin.register(RestaurantInfo)
class RestaurantInfoAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'opens_at', 'closes_at')

    def has_add_permission(self, request):
        # Keep this to a single row — edit the existing one instead of adding more.
        return not RestaurantInfo.objects.exists()
