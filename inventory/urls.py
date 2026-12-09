from django.urls import path

from . import views

urlpatterns = [
    path("health", views.health),
    path("medicines", views.medicines),
    path("medicines/<str:name>/dispense", views.dispense),
    path("medicines/<str:name>/history", views.history),
]
