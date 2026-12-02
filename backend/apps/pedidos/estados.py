"""PATRÓN STATE – Ciclo de vida del pedido.

El pedido CAMBIA SU COMPORTAMIENTO según su estado interno: la misma
acción (procesar, cancelar, aplicar descuento) hace cosas distintas o
se rechaza dependiendo de si el pedido está Creado, Procesado o
Cancelado. En lugar de llenar el código de if/elif sobre el estado,
cada estado es una clase con sus propias reglas (GRASP Polimorfismo).

    CREADO ──procesar──> PROCESADO ──pagar──> PAGADO (final)
       │                     │
       └──────cancelar───────┴──cancelar──> CANCELADO (final)
"""
from abc import ABC
from decimal import Decimal


class TransicionInvalida(Exception):
    pass


class EstadoPedido(ABC):
    nombre: str = ""
    afecta_stock: bool = False          # ¿el stock ya fue descontado en este estado?
    acciones: tuple[str, ...] = ()      # lo que la interfaz puede ofrecer

    def _rechazar(self, accion: str):
        raise TransicionInvalida(f"No se puede {accion} un pedido en estado {self.nombre}")

    def agregar_item(self, pedido, producto, cantidad, precio):
        self._rechazar("agregar productos a")

    def procesar(self, pedido, inventario, usuario=None):
        self._rechazar("procesar")

    def aplicar_descuento(self, pedido, porcentaje: Decimal):
        self._rechazar("aplicar descuento a")

    def cancelar(self, pedido, inventario, usuario=None):
        self._rechazar("cancelar")

    def pagar(self, pedido, cobrar):
        """cobrar: función que realiza el cobro. Solo se llama si el estado lo permite."""
        self._rechazar("pagar")


class EstadoCreado(EstadoPedido):
    nombre = "CREADO"
    acciones = ("agregar_item", "procesar", "aplicar_descuento", "cancelar")

    def agregar_item(self, pedido, producto, cantidad, precio):
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a cero")
        pedido.items.create(producto=producto, cantidad=cantidad, precio_unitario=precio)

    def procesar(self, pedido, inventario, usuario=None):
        if not pedido.items.exists():
            raise TransicionInvalida("El pedido no tiene productos")
        for item in pedido.items.select_related("producto"):
            inventario.registrar_salida(item.producto, item.cantidad, usuario)   # dispara Observer
        pedido.estado = EstadoProcesado.nombre

    def aplicar_descuento(self, pedido, porcentaje: Decimal):
        porcentaje = Decimal(porcentaje)
        if not Decimal("0") < porcentaje <= Decimal("50"):
            raise ValueError("El descuento debe estar entre 0.01% y 50%")
        pedido.descuento_porcentaje = porcentaje

    def cancelar(self, pedido, inventario, usuario=None):
        pedido.estado = EstadoCancelado.nombre


class EstadoProcesado(EstadoPedido):
    nombre = "PROCESADO"
    afecta_stock = True
    acciones = ("pagar", "cancelar")

    def pagar(self, pedido, cobrar):
        """El monto lo calcula el servidor (pedido.total), nunca el navegador.
        Solo un pago APROBADO hace avanzar el pedido a PAGADO."""
        resultado = cobrar(pedido.total())
        if resultado.aprobado:
            pedido.registrar_pago(resultado)
            pedido.estado = EstadoPagado.nombre
        return resultado

    def cancelar(self, pedido, inventario, usuario=None):
        for item in pedido.items.select_related("producto"):
            inventario.registrar_entrada(item.producto, item.cantidad, usuario)  # devuelve stock
        pedido.estado = EstadoCancelado.nombre


class EstadoPagado(EstadoPedido):
    """Estado final: el pedido ya fue cobrado; no admite cambios ni reversión."""
    nombre = "PAGADO"
    afecta_stock = True
    acciones = ()


class EstadoCancelado(EstadoPedido):
    nombre = "CANCELADO"
    acciones = ()


ESTADOS = {e.nombre: e() for e in (EstadoCreado, EstadoProcesado, EstadoPagado, EstadoCancelado)}


def obtener_estado(nombre: str) -> EstadoPedido:
    return ESTADOS[nombre]
