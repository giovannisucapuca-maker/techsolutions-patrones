"""Simulación de los SDK de cada proveedor (servicios EXTERNOS).

Cada proveedor tiene una interfaz distinta e INCOMPATIBLE con la
plataforma: nombres de métodos, parámetros, monedas y formatos de
respuesta diferentes. Representan librerías de terceros, por eso NO
se modifican: para usarlas se crean adaptadores.

Nota: son simulaciones académicas (no se conectan a las APIs reales).
"""
import uuid


class PayPalSDK:
    """Trabaja en dólares y en centavos; responde con un diccionario."""
    TIPO_CAMBIO = 3.75  # PEN por USD (valor fijo de simulación)

    def create_payment(self, amount_cents_usd: int, payer_email: str) -> dict:
        if "@" not in payer_email:
            return {"status": "FAILED", "id": None, "error": "INVALID_EMAIL"}
        return {"status": "COMPLETED", "id": f"PAYID-{uuid.uuid4().hex[:10].upper()}", "error": None}


class YapeAPI:
    """Trabaja en soles, cobra a un celular y responde con una tupla."""
    LIMITE_SOLES = 500  # límite por operación (simulado)

    def enviar_cobro(self, celular: str, monto_soles: float) -> tuple[bool, str]:
        if len(celular) != 9 or not celular.startswith("9"):
            return False, "Número de celular inválido"
        if monto_soles > self.LIMITE_SOLES:
            return False, f"Yape no permite cobros mayores a S/ {self.LIMITE_SOLES}"
        return True, f"YP{uuid.uuid4().int % 10**10:010d}"


class PlinClient:
    """Recibe y devuelve diccionarios con claves en inglés y montos en céntimos."""

    def request_transfer(self, payload: dict) -> dict:
        phone = payload.get("phone_number", "")
        if len(phone) != 9:
            return {"code": 400, "transaction": None, "detail": "Invalid phone"}
        return {"code": 200, "transaction": f"PLN-{uuid.uuid4().hex[:8]}", "detail": "OK"}