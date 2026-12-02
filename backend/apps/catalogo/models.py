from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name_plural = "categorías"

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    """Producto del catálogo.

    GRASP – Information Expert: el producto conoce su stock y su mínimo,
    por eso él mismo responde si está por debajo del mínimo (RF5, RF6).
    """
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=120)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="productos")
    precio_base = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.00"))]
    )
    stock = models.PositiveIntegerField(default=0)
    stock_minimo = models.PositiveIntegerField(default=5, help_text="RF6: configurable por producto")
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def esta_bajo_minimo(self) -> bool:
        return self.stock < self.stock_minimo

    def __str__(self):
        return f"{self.codigo} – {self.nombre}"
