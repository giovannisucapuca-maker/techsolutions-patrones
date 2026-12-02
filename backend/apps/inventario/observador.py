"""PATRÓN OBSERVER – Alertas automáticas de stock bajo (RF5).

- Subject (sujeto):      SujetoInventario. Mantiene la lista de
                         observadores y les avisa cada vez que cambia
                         el stock de un producto.
- Observer:              Observador (interfaz con el método actualizar).
- ConcreteObservers:     AlertaStockBajoObserver -> crea notificaciones
                         para Gerente y Compras.
                         RegistroMovimientoObserver -> guarda el
                         historial de movimientos.

Relación uno a muchos: un cambio de stock notifica a TODOS los
observadores suscritos. El sujeto no sabe qué hace cada uno; solo
llama a actualizar(). Se pueden agregar observadores nuevos (ej. envío
de correo o WhatsApp) sin tocar el sujeto.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass

from apps.catalogo.models import Producto
from apps.usuarios.models import Usuario

from .models import MovimientoInventario, Notificacion


@dataclass(frozen=True)
class EventoStock:
    """Información que el sujeto envía a sus observadores."""
    producto: Producto
    tipo: str
    cantidad: int
    stock_anterior: int
    stock_actual: int
    usuario: Usuario | None = None

    @property
    def cruzo_el_minimo(self) -> bool:
        """True solo cuando el stock PASA a estar por debajo del mínimo.
        Evita enviar la misma alerta cada vez que se vende otra unidad."""
        minimo = self.producto.stock_minimo
        return self.stock_actual < minimo and (
            self.stock_anterior >= minimo or self.tipo == MovimientoInventario.AJUSTE_MINIMO
        )


class Observador(ABC):
    @abstractmethod
    def actualizar(self, evento: EventoStock) -> None:
        ...


class SujetoInventario:
    """Subject: administra suscripciones y notifica cambios."""

    def __init__(self):
        self._observadores: list[Observador] = []

    def suscribir(self, observador: Observador) -> None:
        if observador not in self._observadores:
            self._observadores.append(observador)

    def desuscribir(self, observador: Observador) -> None:
        self._observadores.remove(observador)

    def notificar(self, evento: EventoStock) -> None:
        for observador in self._observadores:
            observador.actualizar(evento)

    @property
    def observadores(self) -> list[Observador]:
        return list(self._observadores)


class AlertaStockBajoObserver(Observador):
    """Notifica a los usuarios con rol Gerente y Compras (RF5)."""

    def actualizar(self, evento: EventoStock) -> None:
        if not evento.cruzo_el_minimo:
            return
        p = evento.producto
        mensaje = (f"Stock bajo: {p.nombre} ({p.codigo}) tiene {evento.stock_actual} "
                   f"unidades; el mínimo es {p.stock_minimo}.")
        destinatarios = [u for u in Usuario.objects.filter(is_active=True) if u.recibe_alertas_stock()]
        Notificacion.objects.bulk_create(
            [Notificacion(usuario=u, producto=p, mensaje=mensaje) for u in destinatarios]
        )


class RegistroMovimientoObserver(Observador):
    """Guarda cada cambio de stock en el historial."""

    def actualizar(self, evento: EventoStock) -> None:
        MovimientoInventario.objects.create(
            producto=evento.producto, tipo=evento.tipo, cantidad=evento.cantidad,
            stock_anterior=evento.stock_anterior, stock_resultante=evento.stock_actual,
            usuario=evento.usuario,
        )


def crear_sujeto_por_defecto() -> SujetoInventario:
    sujeto = SujetoInventario()
    sujeto.suscribir(RegistroMovimientoObserver())
    sujeto.suscribir(AlertaStockBajoObserver())
    return sujeto
