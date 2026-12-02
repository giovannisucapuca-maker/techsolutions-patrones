"""PATRÓN MEMENTO – Instantánea del pedido para poder restaurarlo (RF8).

- Originator: Pedido (crea su memento y se restaura desde él).
- Memento:    PedidoMemento (inmutable: frozen=True, nadie lo modifica).
- Caretaker:  InvocadorPedidos / RegistroComando (lo guarda sin
              conocer ni alterar su contenido).

El memento guarda el estado, el descuento y los ítems tal como estaban
ANTES de ejecutar un comando.
"""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class PedidoMemento:
    estado: str
    descuento_porcentaje: str
    items: tuple   # ((producto_id, cantidad, precio_unitario), ...)

    def a_dict(self) -> dict:
        datos = asdict(self)
        datos["items"] = [list(i) for i in self.items]
        return datos

    @classmethod
    def desde_dict(cls, datos: dict) -> "PedidoMemento":
        return cls(datos["estado"], datos["descuento_porcentaje"],
                   tuple(tuple(i) for i in datos["items"]))
