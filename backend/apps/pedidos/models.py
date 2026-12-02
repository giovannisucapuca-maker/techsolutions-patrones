from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.catalogo.models import Producto

from .estados import EstadoCreado, EstadoPedido, obtener_estado
from .memento import PedidoMemento


class Pedido(models.Model):
    """Pedido de venta.

    - State:      su comportamiento depende de estado_actual.
    - Memento:    es el Originator (crear_memento / restaurar_desde).
    - GRASP Experto: calcula su propio subtotal y total.
    """
    cliente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                related_name="pedidos")
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                   related_name="+")
    estado = models.CharField(max_length=10, default=EstadoCreado.nombre)
    descuento_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))
    # Datos del pago (se llenan solo cuando el pago es aprobado)
    pasarela_pago = models.CharField(max_length=20, blank=True)
    referencia_pago = models.CharField(max_length=60, blank=True)
    monto_pagado = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    comprobante = models.CharField(max_length=20, blank=True)
    pagado_en = models.DateTimeField(null=True, blank=True)
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado"]

    @property
    def codigo(self) -> str:
        return f"PED-{self.pk:05d}"

    # ---------- State ----------
    @property
    def estado_actual(self) -> EstadoPedido:
        return obtener_estado(self.estado)

    # ---------- Experto en información ----------
    def subtotal(self) -> Decimal:
        return sum((i.subtotal for i in self.items.all()), Decimal("0.00"))

    def monto_descuento(self) -> Decimal:
        return (self.subtotal() * self.descuento_porcentaje / 100).quantize(Decimal("0.01"))

    def total(self) -> Decimal:
        return self.subtotal() - self.monto_descuento()

    def registrar_pago(self, resultado_pago) -> None:
        """Guarda los datos del pago aprobado y emite el comprobante (boleta)."""
        self.pasarela_pago = resultado_pago.pasarela
        self.referencia_pago = resultado_pago.referencia
        self.monto_pagado = self.total()
        self.comprobante = f"B001-{self.pk:06d}"
        self.pagado_en = timezone.now()

    # ---------- Memento (Originator) ----------
    def crear_memento(self) -> PedidoMemento:
        items = tuple((i.producto_id, i.cantidad, str(i.precio_unitario))
                      for i in self.items.order_by("id"))
        return PedidoMemento(self.estado, str(self.descuento_porcentaje), items)

    def restaurar_desde(self, memento: PedidoMemento) -> None:
        self.estado = memento.estado
        self.descuento_porcentaje = Decimal(memento.descuento_porcentaje)
        self.items.all().delete()
        ItemPedido.objects.bulk_create([
            ItemPedido(pedido=self, producto_id=pid, cantidad=cant, precio_unitario=Decimal(precio))
            for pid, cant, precio in memento.items
        ])
        self.save()

    def __str__(self):
        return f"{self.codigo} ({self.estado})"


class ItemPedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="items")
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def subtotal(self) -> Decimal:
        return self.precio_unitario * self.cantidad


class RegistroComando(models.Model):
    """Historial de comandos ejecutados (RF7). Guarda el memento del
    estado ANTERIOR a cada comando para poder restaurarlo (RF8)."""
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="historial")
    comando = models.CharField(max_length=20)
    descripcion = models.CharField(max_length=200)
    estado_antes = models.CharField(max_length=10, blank=True)
    estado_despues = models.CharField(max_length=10)
    memento = models.JSONField(null=True, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    deshecho = models.BooleanField(default=False)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "registro de comando"
        verbose_name_plural = "historial de comandos"
