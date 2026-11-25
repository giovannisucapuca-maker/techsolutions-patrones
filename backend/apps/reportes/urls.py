from django.urls import path

from . import views

urlpatterns = [
    path("accesos/", views.historial_accesos, name="reportes-accesos"),
    path("<str:tipo>/", views.obtener_reporte, name="reporte"),
]