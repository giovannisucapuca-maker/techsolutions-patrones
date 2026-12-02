from django.urls import path

from . import views

urlpatterns = [
    path("configuracion/", views.configuracion, name="precios-configuracion"),
    path("simular/<int:pk>/", views.simular, name="precios-simular"),
]
