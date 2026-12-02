from django.conf import settings
from django.db import models


class ConfiguracionPasarela(models.Model):
    """RF2: el administrador habilita o deshabilita cada pasarela."""
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=50)
    habilitada = models.BooleanField(default=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "configuración de pasarela"
        verbose_name_plural = "configuración de pasarelas"

    def __str__(self):
        return f"{self.nombre} ({'habilitada' if self.habilitada else 'deshabilitada'})"


class Transaccion(models.Model):
    """Registro de cada intento de pago (trazabilidad / auditoría)."""
    pedido_id = models.CharField(max_length=30)
    pasarela = models.CharField(max_length=20)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    estado = models.CharField(max_length=10)
    referencia = models.CharField(max_length=60, blank=True)
    mensaje = models.CharField(max_length=200)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha"]
        verbose_name_plural = "transacciones"
