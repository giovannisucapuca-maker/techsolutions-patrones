from django.urls import path

from . import views

urlpatterns = [
    path("productos/", views.listar_stock, name="inventario-productos"),
    path("productos/<int:pk>/minimo/", views.configurar_minimo, name="inventario-minimo"),
    path("productos/<int:pk>/movimiento/", views.registrar_movimiento, name="inventario-movimiento"),
    path("productos/<int:pk>/historial/", views.historial_movimientos, name="inventario-historial"),
    path("notificaciones/", views.mis_notificaciones, name="notificaciones"),
    path("notificaciones/<int:pk>/leer/", views.marcar_leida, name="notificacion-leer"),
]
