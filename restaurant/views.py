from django.shortcuts import render
from .models import RestaurantInfo


def about(request):
    info = RestaurantInfo.objects.first()
    return render(request, 'restaurant/about.html', {'info': info})
