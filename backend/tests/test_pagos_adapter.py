"""Pruebas del patrón Adapter (RF1) y de la configuración de pasarelas (RF2)."""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.pagos.adaptadores import (PasarelaPago, PayPalAdapter, PlinAdapter,
                                    RegistroPasarelas, YapeAdapter, registrar_pasarela)
from apps.pagos.dominio import EstadoPago, ResultadoPago, SolicitudPago
from apps.pagos.models import Transaccion
from apps.pagos.servicios import PasarelaNoDisponible, ServicioPagos
from apps.usuarios.models import Rol, Usuario


# ---------- Adapter: cada adaptador traduce y devuelve un resultado uniforme ----------

@pytest.mark.parametrize("adaptador, datos", [
    (PayPalAdapter(), {"email": "cliente@correo.com"}),
    (YapeAdapter(), {"celular": "987654321"}),
    (PlinAdapter(), {"celular": "912345678"}),
])
def test_cp01_cada_adaptador_devuelve_resultado_uniforme(adaptador, datos):
    resultado = adaptador.procesar(SolicitudPago("PED-1", Decimal("150.00"), datos))
    assert isinstance(resultado, ResultadoPago)
    assert resultado.estado == EstadoPago.APROBADO
    assert resultado.referencia


def test_yape_rechaza_monto_mayor_al_limite():
    resultado = YapeAdapter().procesar(SolicitudPago("PED-2", Decimal("800"), {"celular": "987654321"}))
    assert resultado.estado == EstadoPago.RECHAZADO
    assert "500" in resultado.mensaje


def test_paypal_rechaza_email_invalido():
    resultado = PayPalAdapter().procesar(SolicitudPago("PED-3", Decimal("50"), {"email": "sin-arroba"}))
    assert resultado.estado == EstadoPago.RECHAZADO


def test_registro_contiene_las_tres_pasarelas():
    assert {"PAYPAL", "YAPE", "PLIN"} <= set(RegistroPasarelas.disponibles())


# ---------- Servicio (cliente del Adapter) ----------

@pytest.mark.django_db
def test_cp02_pasarela_deshabilitada_no_se_puede_usar():
    ServicioPagos.sincronizar_configuracion()
    ServicioPagos.cambiar_estado("YAPE", False)
    with pytest.raises(PasarelaNoDisponible):
        ServicioPagos.procesar_pago("YAPE", "PED-4", Decimal("20"), {"celular": "987654321"})


@pytest.mark.django_db
def test_pago_queda_registrado_como_transaccion():
    ServicioPagos.procesar_pago("PLIN", "PED-5", Decimal("75"), {"celular": "912345678"})
    t = Transaccion.objects.get(pedido_id="PED-5")
    assert t.estado == "APROBADO" and t.pasarela == "PLIN"


@pytest.mark.django_db
def test_nueva_pasarela_sin_modificar_el_servicio():
    """Extensibilidad: se agrega 'Tunki' y ServicioPagos funciona sin cambios."""
    @registrar_pasarela
    class TunkiAdapter(PasarelaPago):
        codigo, nombre = "TUNKI", "Tunki"

        def procesar(self, solicitud):
            return ResultadoPago(EstadoPago.APROBADO, "TK-1", "Aprobado por Tunki")

    try:
        resultado = ServicioPagos.procesar_pago("TUNKI", "PED-6", Decimal("10"), {})
        assert resultado.aprobado
    finally:
        RegistroPasarelas._pasarelas.pop("TUNKI")


# ---------- API: RF2 solo el administrador configura ----------

@pytest.fixture
def api():
    return APIClient()


def crear_usuario(rol):
    return Usuario.objects.create_user(f"u_{rol}", password="clave12345", rol=rol)


@pytest.mark.django_db
def test_rf2_admin_puede_deshabilitar_pasarela(api):
    api.force_authenticate(crear_usuario(Rol.ADMINISTRADOR))
    api.get("/api/pagos/pasarelas/")
    r = api.patch("/api/pagos/pasarelas/PLIN/", {"habilitada": False}, format="json")
    assert r.status_code == 200 and r.data["habilitada"] is False


@pytest.mark.django_db
def test_rf2_vendedor_no_puede_configurar_pasarelas(api):
    api.force_authenticate(crear_usuario(Rol.VENDEDOR))
    r = api.patch("/api/pagos/pasarelas/PLIN/", {"habilitada": False}, format="json")
    assert r.status_code == 403


@pytest.mark.django_db
def test_cliente_solo_ve_pasarelas_habilitadas(api):
    ServicioPagos.sincronizar_configuracion()
    ServicioPagos.cambiar_estado("PAYPAL", False)
    api.force_authenticate(crear_usuario(Rol.CLIENTE))
    codigos = [p["codigo"] for p in api.get("/api/pagos/pasarelas/").data]
    assert "PAYPAL" not in codigos and "YAPE" in codigos


@pytest.mark.django_db
def test_api_procesar_pago_aprobado(api):
    api.force_authenticate(crear_usuario(Rol.ADMINISTRADOR))
    r = api.post("/api/pagos/procesar/", {"pasarela": "yape", "pedido_id": "PED-7",
                                          "monto": "45.50", "celular": "987654321"}, format="json")
    assert r.status_code == 201 and r.data["estado"] == "APROBADO"


@pytest.mark.django_db
def test_cobro_directo_no_permitido_a_clientes(api):
    api.force_authenticate(crear_usuario(Rol.CLIENTE))
    r = api.post("/api/pagos/procesar/", {"pasarela": "yape", "pedido_id": "X",
                                          "monto": "1.00", "celular": "987654321"}, format="json")
    assert r.status_code == 403
