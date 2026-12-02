from django.conf import settings
from django.db import models


class AccesoReporte(models.Model):
    """Auditoría: cada intento de ver un reporte queda registrado (RNF10)."""
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    tipo = models.CharField(max_length=20)
    permitido = models.BooleanField()
    desde_cache = models.BooleanField(default=False)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "acceso a reporte"
        verbose_name_plural = "accesos a reportes"

    def __str__(self):
        return f"{self.usuario} · {self.tipo} · {'permitido' if self.permitido else 'DENEGADO'}"
