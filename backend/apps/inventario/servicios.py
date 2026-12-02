"""Servicio de inventario: única puerta para cambiar el stock.

GRASP:
- Controlador: coordina los casos de uso de inventario.
- Experto en información: Producto decide si está bajo el mínimo.
- Bajo acoplamiento: el servicio no sabe quién recibe las alertas;
  solo avisa al sujeto, y el sujeto avisa a sus observadores.
"""
from django.db import transaction

from apps.catalogo.models import Producto

from .models import MovimientoInventario
from .observador import EventoStock, SujetoInventario, crear_sujeto_por_defecto


class StockInsuficiente(Exception):
    pass


class ServicioInventario:

    def __init__(self, sujeto: SujetoInventario | None = None):
        self.sujeto = sujeto or crear_sujeto_por_defecto()

    @transaction.atomic
    def registrar_salida(self, producto: Producto, cantidad: int, usuario=None) -> Producto:
        producto = Producto.objects.select_for_update().get(pk=producto.pk)
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a cero")
        if cantidad > producto.stock:
            raise StockInsuficiente(f"Solo hay {producto.stock} unidades de {producto.nombre}")
        return self._cambiar_stock(producto, producto.stock - cantidad,
                                   MovimientoInventario.SALIDA, cantidad, usuario)

    @transaction.atomic
    def registrar_entrada(self, producto: Producto, cantidad: int, usuario=None) -> Producto:
        producto = Producto.objects.select_for_update().get(pk=producto.pk)
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a cero")
        return self._cambiar_stock(producto, producto.stock + cantidad,
                                   MovimientoInventario.ENTRADA, cantidad, usuario)

    @transaction.atomic
    def configurar_minimo(self, producto: Producto, nuevo_minimo: int, usuario=None) -> Producto:
        """RF6: el mínimo es configurable por producto. Si el nuevo mínimo
        deja al producto por debajo, también se dispara la alerta."""
        if nuevo_minimo < 0:
            raise ValueError("El mínimo no puede ser negativo")
        producto.stock_minimo = nuevo_minimo
        producto.save(update_fields=["stock_minimo"])
        self.sujeto.notificar(EventoStock(producto, MovimientoInventario.AJUSTE_MINIMO, 0,
                                          producto.stock, producto.stock, usuario))
        return producto

    def _cambiar_stock(self, producto, nuevo_stock, tipo, cantidad, usuario) -> Producto:
        anterior = producto.stock
        producto.stock = nuevo_stock
        producto.save(update_fields=["stock"])
        self.sujeto.notificar(EventoStock(producto, tipo, cantidad, anterior, nuevo_stock, usuario))
        return producto
