"""PATRÓN ADAPTER – Integración de pasarelas de pago (RF1).

- Target:   PasarelaPago (la interfaz que espera la plataforma).
- Adaptee:  PayPalSDK, YapeAPI, PlinClient (interfaces incompatibles)
            y el SDK oficial de Mercado Pago (ver adaptador_mercadopago.py).
- Adapter:  PayPalAdapter, YapeAdapter, PlinAdapter, MercadoPagoAdapter.
- Client:   ServicioPagos (nunca conoce los SDK).

Mejora (nivel sobresaliente): RegistroPasarelas. Cada adaptador se
registra solo con el decorador @registrar_pasarela. Para agregar una
pasarela nueva (ej. Mercado Pago) basta con crear su adaptador: el código
cliente NO se modifica (principio abierto/cerrado, GRASP Variaciones
Protegidas).
"""
from abc import ABC, abstractmethod
from decimal import Decimal

from .dominio import EstadoPago, ResultadoPago, SolicitudPago
from .pasarelas_externas import PayPalSDK, PlinClient, YapeAPI


class PasarelaPago(ABC):
    """Target: contrato común de todas las pasarelas."""
    codigo: str = ""
    nombre: str = ""

    @classmethod
    def configurada(cls) -> bool:
        """¿Tiene lo necesario para operar (ej. llaves de API)? Las simuladas siempre sí."""
        return True

    @classmethod
    def datos_publicos(cls) -> dict:
        """Datos NO secretos que necesita el navegador (ej. la llave pública)."""
        return {}

    @abstractmethod
    def procesar(self, solicitud: SolicitudPago) -> ResultadoPago:
        ...


class RegistroPasarelas:
    """Catálogo de adaptadores disponibles (GRASP Fabricación Pura / Creador)."""
    _pasarelas: dict[str, type[PasarelaPago]] = {}

    @classmethod
    def registrar(cls, clase: type[PasarelaPago]) -> type[PasarelaPago]:
        cls._pasarelas[clase.codigo] = clase
        return clase

    @classmethod
    def obtener(cls, codigo: str) -> PasarelaPago:
        try:
            return cls._pasarelas[codigo]()
        except KeyError:
            raise ValueError(f"Pasarela '{codigo}' no registrada")

    @classmethod
    def esta_configurada(cls, codigo: str) -> bool:
        clase = cls._pasarelas.get(codigo)
        return bool(clase and clase.configurada())

    @classmethod
    def datos_publicos(cls, codigo: str) -> dict:
        clase = cls._pasarelas.get(codigo)
        return clase.datos_publicos() if clase and clase.configurada() else {}

    @classmethod
    def disponibles(cls) -> dict[str, str]:
        return {codigo: clase.nombre for codigo, clase in cls._pasarelas.items()}


registrar_pasarela = RegistroPasarelas.registrar


@registrar_pasarela
class PayPalAdapter(PasarelaPago):
    codigo = "PAYPAL"
    nombre = "PayPal"

    def __init__(self, sdk: PayPalSDK | None = None):
        self.sdk = sdk or PayPalSDK()

    def procesar(self, solicitud: SolicitudPago) -> ResultadoPago:
        # Traducción: soles -> centavos de dólar, datos_cliente -> email
        centavos_usd = int((solicitud.monto / Decimal(str(PayPalSDK.TIPO_CAMBIO))) * 100)
        respuesta = self.sdk.create_payment(centavos_usd, str(solicitud.datos_cliente.get("email", "")))
        if respuesta["status"] == "COMPLETED":
            return ResultadoPago(EstadoPago.APROBADO, respuesta["id"], "Pago aprobado por PayPal")
        return ResultadoPago(EstadoPago.RECHAZADO, "", f"PayPal rechazó el pago: {respuesta['error']}")


@registrar_pasarela
class YapeAdapter(PasarelaPago):
    codigo = "YAPE"
    nombre = "Yape"

    def __init__(self, api: YapeAPI | None = None):
        self.api = api or YapeAPI()

    def procesar(self, solicitud: SolicitudPago) -> ResultadoPago:
        ok, dato = self.api.enviar_cobro(str(solicitud.datos_cliente.get("celular", "")), float(solicitud.monto))
        if ok:
            return ResultadoPago(EstadoPago.APROBADO, dato, "Pago aprobado por Yape")
        return ResultadoPago(EstadoPago.RECHAZADO, "", dato)


@registrar_pasarela
class PlinAdapter(PasarelaPago):
    codigo = "PLIN"
    nombre = "Plin"

    def __init__(self, cliente: PlinClient | None = None):
        self.cliente = cliente or PlinClient()

    def procesar(self, solicitud: SolicitudPago) -> ResultadoPago:
        payload = {
            "phone_number": str(solicitud.datos_cliente.get("celular", "")),
            "amount_cents": int(solicitud.monto * 100),
            "reference": solicitud.pedido_id,
        }
        respuesta = self.cliente.request_transfer(payload)
        if respuesta["code"] == 200:
            return ResultadoPago(EstadoPago.APROBADO, respuesta["transaction"], "Pago aprobado por Plin")
        return ResultadoPago(EstadoPago.RECHAZADO, "", f"Plin rechazó el pago: {respuesta['detail']}")