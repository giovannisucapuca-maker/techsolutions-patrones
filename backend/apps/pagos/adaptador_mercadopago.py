"""PATRÓN ADAPTER con una API REAL: Mercado Pago (Checkout API + Card Payment Brick).

- Adaptee: el SDK oficial de Mercado Pago (pip install mercadopago), con su propio
  formato: sdk.payment().create({...}) -> {"status": 201, "response": {"id", "status", "status_detail"}}
- Adapter: MercadoPagoAdapter traduce SolicitudPago -> cuerpo de Mercado Pago, y la
  respuesta de Mercado Pago -> ResultadoPago (el idioma común de la plataforma).
- Se registra solo con @registrar_pasarela: ServicioPagos, los comandos y las
  vistas de pedidos NO se modifican (principio abierto/cerrado).

Seguridad:
- Los datos de la tarjeta NUNCA llegan a nuestro servidor: el Brick (en el navegador)
  los envía directo a Mercado Pago y nos entrega un TOKEN de un solo uso.
- El monto lo pone el servidor (solicitud.monto); el que envía el navegador se ignora.
- Las llaves se leen del .env. Sin llaves, la pasarela queda "no configurada" y no se ofrece.
"""
import uuid

import mercadopago
from django.conf import settings
from mercadopago.config import RequestOptions

from .adaptadores import PasarelaPago, registrar_pasarela
from .dominio import EstadoPago, ResultadoPago, SolicitudPago

# status_detail de Mercado Pago -> mensaje entendible para el cliente
MOTIVOS = {
    "cc_rejected_insufficient_amount": "fondos insuficientes",
    "cc_rejected_bad_filled_security_code": "código de seguridad incorrecto",
    "cc_rejected_bad_filled_date": "fecha de vencimiento incorrecta",
    "cc_rejected_bad_filled_other": "revisa los datos de la tarjeta",
    "cc_rejected_bad_filled_card_number": "número de tarjeta incorrecto",
    "cc_rejected_call_for_authorize": "debes autorizar el pago con tu banco",
    "cc_rejected_card_disabled": "la tarjeta está deshabilitada",
    "cc_rejected_duplicated_payment": "pago duplicado",
    "cc_rejected_high_risk": "rechazado por seguridad",
    "cc_rejected_max_attempts": "superaste el número de intentos",
    "cc_rejected_other_reason": "el banco rechazó el pago",
    "pending_contingency": "el pago quedó en revisión",
    "pending_review_manual": "el pago quedó en revisión",
}


@registrar_pasarela
class MercadoPagoAdapter(PasarelaPago):
    codigo = "MERCADOPAGO"
    nombre = "Tarjeta (Mercado Pago)"

    def __init__(self, sdk=None):
        self._sdk = sdk                     # se puede inyectar un SDK falso en las pruebas

    @classmethod
    def configurada(cls) -> bool:
        return bool(settings.MERCADOPAGO_ACCESS_TOKEN and settings.MERCADOPAGO_PUBLIC_KEY)

    @classmethod
    def datos_publicos(cls) -> dict:
        return {"public_key": settings.MERCADOPAGO_PUBLIC_KEY}   # la pública sí puede ir al navegador

    @property
    def sdk(self):
        if self._sdk is None:
            self._sdk = mercadopago.SDK(settings.MERCADOPAGO_ACCESS_TOKEN)
        return self._sdk

    @staticmethod
    def _cuerpo(solicitud: SolicitudPago) -> dict:
        """Traducción: SolicitudPago -> formato de la API de pagos de Mercado Pago."""
        d = solicitud.datos_cliente
        payer = d.get("payer") if isinstance(d.get("payer"), dict) else {}
        cuerpo = {
            "transaction_amount": float(solicitud.monto),          # monto del SERVIDOR
            "token": str(d["token"]),
            "installments": int(d.get("installments") or 1),
            "payment_method_id": str(d["payment_method_id"]),
            "description": f"TechSolutions - pedido {solicitud.pedido_id}",
            "external_reference": solicitud.pedido_id,
            "payer": {"email": str(payer.get("email") or d.get("email") or "")},
        }
        if d.get("issuer_id"):
            cuerpo["issuer_id"] = int(d["issuer_id"])
        ident = payer.get("identification")
        if isinstance(ident, dict) and ident.get("number"):
            cuerpo["payer"]["identification"] = {"type": str(ident.get("type", "")), "number": str(ident["number"])}
        return cuerpo

    def procesar(self, solicitud: SolicitudPago) -> ResultadoPago:
        d = solicitud.datos_cliente
        if not d.get("token") or not d.get("payment_method_id"):
            return ResultadoPago(EstadoPago.RECHAZADO, "", "Faltan los datos de la tarjeta")
        try:
            cuerpo = self._cuerpo(solicitud)
        except (TypeError, ValueError):
            return ResultadoPago(EstadoPago.RECHAZADO, "", "Los datos de la tarjeta no son válidos")

        # La llave de idempotencia evita cobrar dos veces si la petición se reintenta
        opciones = RequestOptions(custom_headers={"x-idempotency-key": str(uuid.uuid4())})
        try:
            respuesta = self.sdk.payment().create(cuerpo, opciones)
        except Exception:                                    # sin internet, timeout, etc.
            return ResultadoPago(EstadoPago.ERROR, "", "No se pudo conectar con Mercado Pago. Intenta de nuevo.")

        pago = respuesta.get("response") or {}
        if respuesta.get("status") in (200, 201) and pago.get("status") == "approved":
            return ResultadoPago(EstadoPago.APROBADO, f"MP-{pago['id']}", "Pago aprobado por Mercado Pago")
        motivo = pago.get("status_detail") or pago.get("message") or "error desconocido"
        return ResultadoPago(EstadoPago.RECHAZADO, str(pago.get("id") or ""),
                             f"Mercado Pago rechazó el pago: {MOTIVOS.get(motivo, motivo)}"[:200])
