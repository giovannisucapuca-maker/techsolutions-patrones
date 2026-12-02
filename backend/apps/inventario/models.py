from django.conf import settings
from django.db import models

from apps.catalogo.models import Producto


class MovimientoInventario(models.Model):
    """Historial de entradas y salidas de stock (trazabilidad)."""
    ENTRADA, SALIDA, AJUSTE_MINIMO = "ENTRADA", "SALIDA", "AJUSTE_MINIMO"
    TIPOS = [(ENTRADA, "Entrada"), (SALIDA, "Salida"), (AJUSTE_MINIMO, "Ajuste de mínimo")]

    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="movimientos")
    tipo = models.CharField(max_length=15, choices=TIPOS)
    cantidad = models.PositiveIntegerField(default=0)
    stock_anterior = models.PositiveIntegerField()
    stock_resultante = models.PositiveIntegerField()
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha"]
        verbose_name_plural = "movimientos de inventario"


class Notificacion(models.Model):
    """Alerta enviada a un usuario (RF5)."""
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="notificaciones")
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    mensaje = models.CharField(max_length=200)
    leida = models.BooleanField(default=False)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "notificación"
        verbose_name_plural = "notificaciones"

    def __str__(self):
        return f"{self.usuario}: {self.mensaje}"
