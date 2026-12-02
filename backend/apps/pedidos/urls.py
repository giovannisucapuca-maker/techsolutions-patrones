from django.urls import path

from . import views

urlpatterns = [
    path("", views.pedidos, name="pedidos"),
    path("lote/", views.lote, name="pedidos-lote"),
    path("<int:pk>/", views.detalle, name="pedido-detalle"),
    path("<int:pk>/historial/", views.historial, name="pedido-historial"),
    path("<int:pk>/deshacer/", views.deshacer, name="pedido-deshacer"),
    path("<int:pk>/restaurar/", views.restaurar, name="pedido-restaurar"),
    path("<int:pk>/pagar/", views.pagar, name="pedido-pagar"),
    path("<int:pk>/checkout/", views.checkout, name="pedido-checkout"),
    path("<int:pk>/boleta/", views.boleta, name="pedido-boleta"),
    path("<int:pk>/<str:nombre_accion>/", views.accion, name="pedido-accion"),
]
