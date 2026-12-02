from decimal import Decimal

from django.conf import settings
from django.db import models


class ConfiguracionPrecios(models.Model):
    """RF10: estrategia de precios vigente, elegida por el administrador.
    Es una configuración única (siempre se usa la fila con id=1)."""
    estrategia = models.CharField(max_length=15, default="ESTANDAR")
    porcentaje_descuento = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("10"))
    recargo_demanda = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("10"))
    recargo_temporada = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("15"))
    meses_temporada_alta = models.CharField(max_length=40, default="7,12",
                                            help_text="Meses separados por coma (7=julio, 12=diciembre)")
    actualizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "configuración de precios"
        verbose_name_plural = "configuración de precios"

    @classmethod
    def actual(cls) -> "ConfiguracionPrecios":
        config, _ = cls.objects.get_or_create(pk=1)
        return config

    def parametros(self) -> dict:
        return {"porcentaje_descuento": self.porcentaje_descuento,
                "recargo_demanda": self.recargo_demanda,
                "recargo_temporada": self.recargo_temporada,
                "meses_temporada_alta": self.meses_temporada_alta}

    def __str__(self):
        return f"Estrategia vigente: {self.estrategia}"
