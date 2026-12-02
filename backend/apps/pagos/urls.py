from django.urls import path

from . import views

urlpatterns = [
    path("pasarelas/", views.listar_pasarelas, name="pasarelas"),
    path("pasarelas/<str:codigo>/", views.cambiar_estado_pasarela, name="pasarela-estado"),
    path("procesar/", views.procesar_pago, name="procesar-pago"),
    path("transacciones/", views.listar_transacciones, name="transacciones"),
]
