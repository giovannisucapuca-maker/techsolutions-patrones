"""Pruebas del adaptador de Mercado Pago (API real) SIN conectarse a internet:
se reemplaza el SDK por uno falso que responde como lo haría Mercado Pago."""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalogo.models import Categoria, Producto
from apps.pagos import adaptador_mercadopago
from apps.pagos.adaptador_mercadopago import MercadoPagoAdapter
from apps.pagos.adaptadores import RegistroPasarelas
from apps.pagos.dominio import EstadoPago, SolicitudPago
from apps.pagos.models import Transaccion
from apps.pagos.servicios import PasarelaNoDisponible, ServicioPagos
from apps.usuarios.models import Rol, Usuario

# Lo que entrega el Card Payment Brick del navegador (los datos de la tarjeta ya son un token)
DATOS_BRICK = {
    "token": "tok_prueba_123", "payment_method_id": "visa", "issuer_id": "1000", "installments": 1,
    "transaction_amount": 1,                        # el navegador podría mentir: se ignora
    "payer": {"email": "test@testuser.com", "identification": {"type": "DNI", "number": "12345678"}},
}


class SDKFalso:
    """Imita mercadopago.SDK: sdk.payment().create(cuerpo, opciones) -> {"status", "response"}."""

    def __init__(self, respuesta=None, error=None):
        self.respuesta, self.error = respuesta, error
        self.cuerpo = self.opciones = None
        self.llamadas = 0

    def payment(self):
        return self

    def create(self, cuerpo, opciones=None):
        self.llamadas += 1
        if self.error:
            raise self.error
        self.cuerpo, self.opciones = cuerpo, opciones
        return self.respuesta


APROBADO = {"status": 201, "response": {"id": 123456, "status": "approved", "status_detail": "accredited"}}
SIN_FONDOS = {"status": 201, "response": {"id": 777, "status": "rejected",
                                          "status_detail": "cc_rejected_insufficient_amount"}}


@pytest.fixture
def llaves(settings):
    settings.MERCADOPAGO_ACCESS_TOKEN = "TEST-access-token"
    settings.MERCADOPAGO_PUBLIC_KEY = "TEST-public-key"


@pytest.fixture
def sin_llaves(settings):
    settings.MERCADOPAGO_ACCESS_TOKEN = ""
    settings.MERCADOPAGO_PUBLIC_KEY = ""


# ---------- Adapter: traducción de ida y vuelta ----------

def test_mercadopago_esta_registrado_sin_tocar_el_servicio():
    assert "MERCADOPAGO" in RegistroPasarelas.disponibles()


def test_pago_aprobado_se_traduce_a_resultado_uniforme():
    sdk = SDKFalso(APROBADO)
    r = MercadoPagoAdapter(sdk).procesar(SolicitudPago("PED-000001", Decimal("150.50"), DATOS_BRICK))
    assert r.estado == EstadoPago.APROBADO and r.referencia == "MP-123456"
    # Traducción hacia Mercado Pago
    assert sdk.cuerpo["transaction_amount"] == 150.50                  # monto del servidor, no el del navegador
    assert sdk.cuerpo["token"] == "tok_prueba_123" and sdk.cuerpo["issuer_id"] == 1000
    assert sdk.cuerpo["external_reference"] == "PED-000001"
    assert sdk.cuerpo["payer"]["identification"] == {"type": "DNI", "number": "12345678"}
    assert "x-idempotency-key" in sdk.opciones.custom_headers          # evita cobros duplicados


def test_pago_rechazado_muestra_motivo_entendible():
    r = MercadoPagoAdapter(SDKFalso(SIN_FONDOS)).procesar(SolicitudPago("PED-2", Decimal("80"), DATOS_BRICK))
    assert r.estado == EstadoPago.RECHAZADO and "fondos insuficientes" in r.mensaje


def test_sin_token_no_llama_a_mercadopago():
    sdk = SDKFalso(APROBADO)
    r = MercadoPagoAdapter(sdk).procesar(SolicitudPago("PED-3", Decimal("80"), {"email": "a@b.com"}))
    assert r.estado == EstadoPago.RECHAZADO and sdk.llamadas == 0


def test_sin_conexion_devuelve_error_controlado():
    r = MercadoPagoAdapter(SDKFalso(error=ConnectionError("timeout"))).procesar(
        SolicitudPago("PED-4", Decimal("80"), DATOS_BRICK))
    assert r.estado == EstadoPago.ERROR and "conectar" in r.mensaje


# ---------- Configuración por .env ----------

@pytest.mark.django_db
def test_sin_llaves_no_se_ofrece_ni_se_puede_usar(sin_llaves):
    cliente = Usuario.objects.create_user("cli", password="clave12345", rol=Rol.CLIENTE)
    api = APIClient()
    api.force_authenticate(cliente)
    assert "MERCADOPAGO" not in [p["codigo"] for p in api.get("/api/pagos/pasarelas/").data]
    with pytest.raises(PasarelaNoDisponible):
        ServicioPagos.procesar_pago("MERCADOPAGO", "PED-5", Decimal("10"), DATOS_BRICK)


@pytest.mark.django_db
def test_con_llaves_el_cliente_recibe_solo_la_llave_publica(llaves):
    cliente = Usuario.objects.create_user("cli", password="clave12345", rol=Rol.CLIENTE)
    api = APIClient()
    api.force_authenticate(cliente)
    mp = next(p for p in api.get("/api/pagos/pasarelas/").data if p["codigo"] == "MERCADOPAGO")
    assert mp["datos_publicos"] == {"public_key": "TEST-public-key"}
    assert "TEST-access-token" not in str(mp)                          # la llave secreta nunca sale


# ---------- Flujo completo: el cliente paga su pedido con tarjeta ----------

@pytest.mark.django_db
def test_checkout_con_tarjeta_mercadopago(llaves, monkeypatch):
    sdk = SDKFalso(APROBADO)
    monkeypatch.setattr(adaptador_mercadopago.mercadopago, "SDK", lambda token: sdk)
    cat = Categoria.objects.create(nombre="Accesorios")
    prod = Producto.objects.create(codigo="M1", nombre="Mouse", categoria=cat,
                                   precio_base=Decimal("50.00"), stock=10, stock_minimo=2)
    cliente = Usuario.objects.create_user("cli", password="clave12345", rol=Rol.CLIENTE)
    api = APIClient()
    api.force_authenticate(cliente)
    pedido = api.post("/api/pedidos/", {"items": [{"producto_id": prod.id, "cantidad": 2}]}, format="json").data

    r = api.post(f"/api/pedidos/{pedido['id']}/checkout/", {"pasarela": "MERCADOPAGO", **DATOS_BRICK}, format="json")

    assert r.status_code == 200 and r.data["estado"] == "PAGADO"
    assert r.data["pago"]["referencia"] == "MP-123456" and r.data["pago"]["pasarela"] == "MERCADOPAGO"
    assert sdk.cuerpo["transaction_amount"] == 100.0                  # 2 x 50, calculado por el servidor
    t = Transaccion.objects.get(pedido_id=pedido["codigo"])
    assert t.estado == "APROBADO" and "tok_prueba" not in str(t.__dict__)   # el token no se guarda


@pytest.mark.django_db
def test_checkout_con_tarjeta_rechazada_permite_reintentar(llaves, monkeypatch):
    monkeypatch.setattr(adaptador_mercadopago.mercadopago, "SDK", lambda token: SDKFalso(SIN_FONDOS))
    cat = Categoria.objects.create(nombre="Accesorios")
    prod = Producto.objects.create(codigo="M1", nombre="Mouse", categoria=cat,
                                   precio_base=Decimal("50.00"), stock=10, stock_minimo=2)
    cliente = Usuario.objects.create_user("cli", password="clave12345", rol=Rol.CLIENTE)
    api = APIClient()
    api.force_authenticate(cliente)
    pedido = api.post("/api/pedidos/", {"items": [{"producto_id": prod.id, "cantidad": 1}]}, format="json").data
    r = api.post(f"/api/pedidos/{pedido['id']}/checkout/", {"pasarela": "MERCADOPAGO", **DATOS_BRICK}, format="json")
    assert r.status_code == 402 and "fondos insuficientes" in r.data["detail"]
    assert r.data["pedido"]["estado"] == "PROCESADO" and "pagar" in r.data["pedido"]["acciones_usuario"]
