"""PATRÓN COMMAND – Acciones de pedido encapsuladas como objetos (RF7).

- Command:          ComandoPedido (interfaz: ejecutar / descripcion).
- ConcreteCommands: CrearPedido, ProcesarPedido, AplicarDescuento,
                    CancelarPedido, PagarPedido y RestaurarPedido.
- Receiver:         Pedido (y sus estados, patrón State).
- Invoker:          InvocadorPedidos (ver invocador.py).

Cada solicitud es un objeto: se puede registrar en un historial,
encolar para ejecutarse después y deshacer usando su memento.
"""
from abc import ABC, abstractmethod
from decimal import Decimal

from apps.inventario.servicios import ServicioInventario
from apps.pagos.servicios import ServicioPagos
from apps.precios.servicios import ServicioPrecios

from .memento import PedidoMemento
from .models import Pedido


def precio_vigente(producto) -> Decimal:
    """Precio unitario al crear el pedido: lo calcula la estrategia vigente (Strategy)."""
    return ServicioPrecios.precio_de(producto)


class ComandoPedido(ABC):
    nombre: str = ""
    reversible: bool = True     # False: no guarda memento (no se puede deshacer)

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


class PagarPedidoComando(ComandoPedido):
    """Cobra el pedido con la pasarela elegida (integra Command + State + Adapter).
    Un pago es dinero real: este comando NO es reversible."""
    nombre = "PAGAR"
    reversible = False

    def __init__(self, pedido, pasarela: str, datos_cliente: dict, usuario=None, inventario=None):
        super().__init__(pedido, usuario, inventario)
        self.pasarela = pasarela.upper()
        self.datos_cliente = datos_cliente
        self.resultado = None

    def _cobrar(self, monto):
        return ServicioPagos.procesar_pago(self.pasarela, self.pedido.codigo, monto,
                                           self.datos_cliente, self.usuario)

    def ejecutar(self) -> Pedido:
        self.resultado = self.pedido.estado_actual.pagar(self.pedido, self._cobrar)
        self.pedido.save()
        return self.pedido

    def descripcion(self) -> str:
        if self.resultado and self.resultado.aprobado:
            return f"Pagado con {self.pasarela} · comprobante {self.pedido.comprobante}"
        motivo = self.resultado.mensaje if self.resultado else ""
        return f"Pago rechazado ({self.pasarela}): {motivo}"[:200]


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
    # Los datos de pago pasan tal cual al adaptador (celular, email, token de tarjeta...)
    "pagar": lambda pedido, datos, usuario: PagarPedidoComando(
        pedido, str(datos.get("pasarela", "")),
        {k: v for k, v in datos.items() if k not in ("pasarela", "pedido_id", "accion")}, usuario),
}


def crear_comando(accion: str, pedido: Pedido, datos: dict, usuario=None) -> ComandoPedido:
    try:
        return COMANDOS[accion](pedido, datos, usuario)
    except KeyError:
        raise ValueError(f"Acción desconocida: {accion}")