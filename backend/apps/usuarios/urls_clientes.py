from django.urls import path

from . import clientes

urlpatterns = [
    path("", clientes.clientes, name="clientes"),
    path("dni/<str:dni>/", clientes.buscar_por_dni, name="cliente-dni"),
]
