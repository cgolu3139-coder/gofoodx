from .models import RestaurantInfo


def restaurant_info(request):
    return {'restaurant': RestaurantInfo.objects.first()}
