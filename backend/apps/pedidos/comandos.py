"""PATRÓN COMMAND – Acciones de pedido encapsuladas como objetos (RF7).

- Command:          ComandoPedido (interfaz: ejecutar / descripcion).
- ConcreteCommands: CrearPedido, ProcesarPedido, AplicarDescuento,
                    CancelarPedido y RestaurarPedido.
- Receiver:         Pedido (y sus estados, patrón State).
- Invoker:          InvocadorPedidos (ver invocador.py).

Cada solicitud es un objeto: se puede registrar en un historial,
encolar para ejecutarse después y deshacer usando su memento.
"""
from abc import ABC, abstractmethod
from decimal import Decimal

from apps.inventario.servicios import ServicioInventario
from apps.precios.servicios import ServicioPrecios

from .memento import PedidoMemento
from .models import Pedido


def precio_vigente(producto) -> Decimal:
    """Precio unitario al crear el pedido: lo calcula la estrategia vigente (Strategy)."""
    return ServicioPrecios.precio_de(producto)


class ComandoPedido(ABC):
    nombre: str = ""

    def __init__(self, pedido: Pedido | None = None, usuario=None, inventario=None):
        self.pedido = pedido
        self.usuario = usuario
        self.inventario = inventario or ServicioInventario()

    @abstractmethod
    def ejecutar(self) -> Pedido:
        ...

    def descripcion(self) -> str:
        return self.nombre.capitalize()


class CrearPedidoComando(ComandoPedido):
    nombre = "CREAR"

    def __init__(self, items: list[tuple], cliente=None, usuario=None, inventario=None):
        super().__init__(None, usuario, inventario)
        self.items = items              # [(producto, cantidad), ...]
        self.cliente = cliente

    def ejecutar(self) -> Pedido:
        if not self.items:
            raise ValueError("El pedido debe tener al menos un producto")
        self.pedido = Pedido.objects.create(cliente=self.cliente or self.usuario, creado_por=self.usuario)
        for producto, cantidad in self.items:
            self.pedido.estado_actual.agregar_item(self.pedido, producto, cantidad, precio_vigente(producto))
        return self.pedido

    def descripcion(self) -> str:
        return f"Pedido creado con {len(self.items)} producto(s)"


class ProcesarPedidoComando(ComandoPedido):
    nombre = "PROCESAR"

    def ejecutar(self) -> Pedido:
        self.pedido.estado_actual.procesar(self.pedido, self.inventario, self.usuario)
        self.pedido.save()
        return self.pedido

    def descripcion(self) -> str:
        return "Pedido procesado: stock descontado"


class AplicarDescuentoComando(ComandoPedido):
    nombre = "DESCUENTO"

    def __init__(self, pedido, porcentaje, usuario=None, inventario=None):
        super().__init__(pedido, usuario, inventario)
        self.porcentaje = Decimal(str(porcentaje))

    def ejecutar(self) -> Pedido:
        self.pedido.estado_actual.aplicar_descuento(self.pedido, self.porcentaje)
        self.pedido.save()
        return self.pedido

    def descripcion(self) -> str:
        return f"Descuento de {self.porcentaje}% aplicado"


class CancelarPedidoComando(ComandoPedido):
    nombre = "CANCELAR"

    def ejecutar(self) -> Pedido:
        self.pedido.estado_actual.cancelar(self.pedido, self.inventario, self.usuario)
        self.pedido.save()
        return self.pedido

    def descripcion(self) -> str:
        return "Pedido cancelado"


class RestaurarPedidoComando(ComandoPedido):
    """Restaura un memento manteniendo el stock consistente (RF8)."""
    nombre = "RESTAURAR"

    def __init__(self, pedido, memento: PedidoMemento, etiqueta: str = "",
                 usuario=None, inventario=None):
        super().__init__(pedido, usuario, inventario)
        self.memento = memento
        self.etiqueta = etiqueta

    def ejecutar(self) -> Pedido:
        # 1. Si el estado actual ya había descontado stock, se devuelve.
        if self.pedido.estado_actual.afecta_stock:
            for item in self.pedido.items.select_related("producto"):
                self.inventario.registrar_entrada(item.producto, item.cantidad, self.usuario)
        # 2. El pedido (Originator) vuelve a su estado guardado.
        self.pedido.restaurar_desde(self.memento)
        # 3. Si el estado restaurado descuenta stock, se vuelve a descontar.
        if self.pedido.estado_actual.afecta_stock:
            for item in self.pedido.items.select_related("producto"):
                self.inventario.registrar_salida(item.producto, item.cantidad, self.usuario)
        return self.pedido

    def descripcion(self) -> str:
        return f"Restaurado al estado {self.memento.estado} {self.etiqueta}".strip()


# GRASP Creador: una sola función decide qué comando construir.
COMANDOS = {
    "procesar": lambda pedido, datos, usuario: ProcesarPedidoComando(pedido, usuario),
    "aplicar_descuento": lambda pedido, datos, usuario: AplicarDescuentoComando(
        pedido, datos.get("porcentaje", 0), usuario),
    "cancelar": lambda pedido, datos, usuario: CancelarPedidoComando(pedido, usuario),
}


def crear_comando(accion: str, pedido: Pedido, datos: dict, usuario=None) -> ComandoPedido:
    try:
        return COMANDOS[accion](pedido, datos, usuario)
    except KeyError:
        raise ValueError(f"Acción desconocida: {accion}")