from django.urls import path

from . import gestion

urlpatterns = [
    path("", gestion.usuarios, name="usuarios"),
    path("<int:pk>/", gestion.editar, name="usuario-editar"),
    path("<int:pk>/estado/", gestion.cambiar_estado, name="usuario-estado"),
    path("<int:pk>/clave/", gestion.restablecer_clave, name="usuario-clave"),
]
