from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('create/', views.create, name='create'),
    path('display/<int:player_id>/', views.display, name='display'),
    path('move/<int:player_id>/', views.move, name='move'),
]