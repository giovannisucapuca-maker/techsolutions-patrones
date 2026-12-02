"""Invoker del patrón Command y Caretaker del patrón Memento.

- Ejecuta comandos y los registra en el historial (RF7).
- Antes de cada comando guarda el memento del pedido.
- Permite ENCOLAR comandos y ejecutarlos en lote.
- Permite deshacer el último comando o restaurar un estado anterior (RF8).
"""
from dataclasses import dataclass

from django.db import transaction

from apps.inventario.servicios import StockInsuficiente
from apps.pagos.servicios import PasarelaNoDisponible

from .comandos import ComandoPedido, RestaurarPedidoComando
from .estados import TransicionInvalida
from .memento import PedidoMemento
from .models import Pedido, RegistroComando

ERRORES_DE_NEGOCIO = (TransicionInvalida, StockInsuficiente, PasarelaNoDisponible, ValueError)


class NadaQueDeshacer(Exception):
    pass


@dataclass
class ResultadoCola:
    comando: str
    pedido: str
    ok: bool
    mensaje: str


class InvocadorPedidos:

    def __init__(self):
        self._cola: list[ComandoPedido] = []

    # ---------- Ejecución y registro ----------
    @transaction.atomic
    def ejecutar(self, comando: ComandoPedido) -> Pedido:
        """Si algo falla a mitad de camino, la transacción deshace TODO."""
        memento = comando.pedido.crear_memento() if comando.pedido and comando.reversible else None
        estado_antes = comando.pedido.estado if comando.pedido else ""
        pedido = comando.ejecutar()
        RegistroComando.objects.create(
            pedido=pedido, comando=comando.nombre, descripcion=comando.descripcion(),
            estado_antes=estado_antes, estado_despues=pedido.estado,
            memento=memento.a_dict() if memento else None, usuario=comando.usuario,
        )
        return pedido

    # ---------- Cola de comandos ----------
    def encolar(self, comando: ComandoPedido) -> None:
        self._cola.append(comando)

    @property
    def pendientes(self) -> int:
        return len(self._cola)

    def ejecutar_cola(self) -> list[ResultadoCola]:
        resultados = []
        while self._cola:
            comando = self._cola.pop(0)
            codigo = comando.pedido.codigo if comando.pedido else "nuevo"
            try:
                pedido = self.ejecutar(comando)
                resultados.append(ResultadoCola(comando.nombre, pedido.codigo, True, comando.descripcion()))
            except ERRORES_DE_NEGOCIO as e:
                resultados.append(ResultadoCola(comando.nombre, codigo, False, str(e)))
        return resultados

    # ---------- Memento: restaurar / deshacer ----------
    @transaction.atomic
    def restaurar(self, pedido: Pedido, registro_id: int, usuario=None) -> Pedido:
        """Devuelve el pedido al estado que tenía ANTES del comando indicado."""
        if pedido.estado == "PAGADO":
            raise NadaQueDeshacer("Un pedido pagado no se puede revertir")
        registro = pedido.historial.get(pk=registro_id)
        if registro.memento is None:
            raise NadaQueDeshacer("Esta acción no tiene un estado anterior para restaurar")
        comando = RestaurarPedidoComando(pedido, PedidoMemento.desde_dict(registro.memento),
                                         f"(antes de: {registro.descripcion})", usuario)
        pedido = self.ejecutar(comando)
        pedido.historial.filter(id__gte=registro.id).exclude(comando="RESTAURAR").update(deshecho=True)
        return pedido

    def deshacer_ultimo(self, pedido: Pedido, usuario=None) -> Pedido:
        if pedido.estado == "PAGADO":
            raise NadaQueDeshacer("Un pedido pagado no se puede revertir")
        ultimo = (pedido.historial.filter(deshecho=False).exclude(memento=None)
                  .exclude(comando="RESTAURAR").order_by("-id").first())
        if ultimo is None:
            raise NadaQueDeshacer("No hay acciones para deshacer")
        return self.restaurar(pedido, ultimo.id, usuario)
