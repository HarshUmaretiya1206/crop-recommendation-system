from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('district/<str:district_name>/', views.district_detail, name='district_detail'),
    path('api/fetch-location-data/', views.fetch_location_data, name='fetch_location_data'),
    path('api/get-crop-prices/', views.get_crop_prices, name='get_crop_prices'),
]
