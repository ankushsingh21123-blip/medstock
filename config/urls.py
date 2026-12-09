from django.urls import include, path
from inventory import views

urlpatterns = [
    path("", views.index),
    path("api/", include("inventory.urls")),
]
