"""Objetos de dominio del módulo de pagos.

Son el "idioma común" que entiende la plataforma. Ninguna parte del
sistema conoce los formatos propios de PayPal, Yape o Plin: solo
trabajan con SolicitudPago y ResultadoPago.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class EstadoPago(str, Enum):
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"
    ERROR = "ERROR"


@dataclass(frozen=True)
class SolicitudPago:
    """Lo que la plataforma pide cobrar (siempre en soles)."""
    pedido_id: str
    monto: Decimal
    datos_cliente: dict = field(default_factory=dict)  # ej. {"celular": "987654321"} o {"email": "..."}


@dataclass(frozen=True)
class ResultadoPago:
    """Respuesta uniforme, sin importar qué pasarela se usó."""
    estado: EstadoPago
    referencia: str
    mensaje: str
    pasarela: str = ""

    @property
    def aprobado(self) -> bool:
        return self.estado == EstadoPago.APROBADO
