"""Pruebas del pago de pedidos: Command + State + Adapter trabajando juntos."""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalogo.models import Categoria, Producto
from apps.pagos.models import Transaccion
from apps.pagos.servicios import PasarelaNoDisponible, ServicioPagos
from apps.pedidos.comandos import (CancelarPedidoComando, CrearPedidoComando, PagarPedidoComando,
                                   ProcesarPedidoComando)
from apps.pedidos.estados import EstadoPagado, TransicionInvalida
from apps.pedidos.invocador import InvocadorPedidos, NadaQueDeshacer
from apps.usuarios.models import Rol, Usuario

YAPE_OK = {"celular": "987654321"}


@pytest.fixture
def invocador():
    return InvocadorPedidos()


@pytest.fixture
def cliente(db):
    return Usuario.objects.create_user("cliente", password="clave12345", rol=Rol.CLIENTE)


@pytest.fixture
def pedido_procesado(invocador, cliente):
    cat = Categoria.objects.create(nombre="Accesorios")
    mouse = Producto.objects.create(codigo="M1", nombre="Mouse", categoria=cat,
                                    precio_base=Decimal("50.00"), stock=20, stock_minimo=2)
    pedido = invocador.ejecutar(CrearPedidoComando([(mouse, 2)], usuario=cliente))
    return invocador.ejecutar(ProcesarPedidoComando(pedido))


def test_pago_aprobado_pasa_a_pagado_y_emite_comprobante(invocador, pedido_procesado):
    pedido = invocador.ejecutar(PagarPedidoComando(pedido_procesado, "YAPE", YAPE_OK))
    assert isinstance(pedido.estado_actual, EstadoPagado)
    assert pedido.comprobante == f"B001-{pedido.pk:06d}"
    assert pedido.monto_pagado == Decimal("100.00") and pedido.referencia_pago.startswith("YP")


def test_el_monto_cobrado_lo_calcula_el_servidor(invocador, pedido_procesado):
    invocador.ejecutar(PagarPedidoComando(pedido_procesado, "PLIN", {"celular": "912345678"}))
    assert Transaccion.objects.get(pedido_id=pedido_procesado.codigo).monto == Decimal("100.00")


def test_pago_rechazado_mantiene_procesado_y_queda_registrado(invocador, pedido_procesado):
    comando = PagarPedidoComando(pedido_procesado, "YAPE", {"celular": "123"})
    pedido = invocador.ejecutar(comando)
    assert pedido.estado == "PROCESADO" and not comando.resultado.aprobado
    assert pedido.historial.filter(comando="PAGAR", descripcion__startswith="Pago rechazado").exists()
    assert Transaccion.objects.filter(estado="RECHAZADO").count() == 1


def test_no_se_puede_pagar_un_pedido_creado_ni_se_cobra(invocador, cliente):
    cat = Categoria.objects.create(nombre="X")
    p = Producto.objects.create(codigo="Z1", nombre="Z", categoria=cat, precio_base=10, stock=5, stock_minimo=1)
    pedido = invocador.ejecutar(CrearPedidoComando([(p, 1)], usuario=cliente))
    with pytest.raises(TransicionInvalida):
        invocador.ejecutar(PagarPedidoComando(pedido, "YAPE", YAPE_OK))
    assert Transaccion.objects.count() == 0            # el State impidió el cobro


def test_no_se_puede_pagar_dos_veces(invocador, pedido_procesado):
    invocador.ejecutar(PagarPedidoComando(pedido_procesado, "YAPE", YAPE_OK))
    with pytest.raises(TransicionInvalida):
        invocador.ejecutar(PagarPedidoComando(pedido_procesado, "YAPE", YAPE_OK))
    assert Transaccion.objects.count() == 1


def test_pedido_pagado_no_se_cancela_ni_se_deshace(invocador, pedido_procesado):
    invocador.ejecutar(PagarPedidoComando(pedido_procesado, "YAPE", YAPE_OK))
    with pytest.raises(TransicionInvalida):
        invocador.ejecutar(CancelarPedidoComando(pedido_procesado))
    with pytest.raises(NadaQueDeshacer):
        invocador.deshacer_ultimo(pedido_procesado)


def test_pasarela_deshabilitada_no_cobra(invocador, pedido_procesado):
    ServicioPagos.sincronizar_configuracion()
    ServicioPagos.cambiar_estado("YAPE", False)
    with pytest.raises(PasarelaNoDisponible):
        invocador.ejecutar(PagarPedidoComando(pedido_procesado, "YAPE", YAPE_OK))
    pedido_procesado.refresh_from_db()
    assert pedido_procesado.estado == "PROCESADO"


# ---------- API ----------

def test_api_cliente_paga_su_pedido(cliente, pedido_procesado):
    api = APIClient()
    api.force_authenticate(cliente)
    r = api.post(f"/api/pedidos/{pedido_procesado.id}/pagar/", {"pasarela": "yape", **YAPE_OK,
                                                                "monto": "1.00"}, format="json")
    assert r.status_code == 200 and r.data["estado"] == "PAGADO"
    assert r.data["pago"]["monto"] == "100.00"          # se ignoró el "monto" enviado


def test_api_pago_rechazado_devuelve_402(cliente, pedido_procesado):
    api = APIClient()
    api.force_authenticate(cliente)
    r = api.post(f"/api/pedidos/{pedido_procesado.id}/pagar/", {"pasarela": "paypal", "email": "malo"},
                 format="json")
    assert r.status_code == 402 and r.data["pedido"]["estado"] == "PROCESADO"


def test_api_otro_cliente_no_puede_pagar_pedido_ajeno(pedido_procesado):
    otro = Usuario.objects.create_user("otro", password="clave12345", rol=Rol.CLIENTE)
    api = APIClient()
    api.force_authenticate(otro)
    r = api.post(f"/api/pedidos/{pedido_procesado.id}/pagar/", {"pasarela": "yape", **YAPE_OK}, format="json")
    assert r.status_code == 404
