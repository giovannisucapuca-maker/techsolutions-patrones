"""Pruebas de Command (RF7), Memento (RF8) y State en el módulo de pedidos."""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalogo.models import Categoria, Producto
from apps.inventario.models import Notificacion
from apps.inventario.servicios import StockInsuficiente
from apps.pedidos.comandos import (AplicarDescuentoComando, CancelarPedidoComando,
                                   CrearPedidoComando, ProcesarPedidoComando)
from apps.pedidos.estados import EstadoCancelado, EstadoCreado, EstadoProcesado, TransicionInvalida
from apps.pedidos.invocador import InvocadorPedidos, NadaQueDeshacer
from apps.usuarios.models import Rol, Usuario


@pytest.fixture
def vendedor(db):
    return Usuario.objects.create_user("vendedor", password="clave12345", rol=Rol.VENDEDOR)


@pytest.fixture
def productos(db):
    cat = Categoria.objects.create(nombre="Cómputo")
    mouse = Producto.objects.create(codigo="M1", nombre="Mouse", categoria=cat,
                                    precio_base=Decimal("50.00"), stock=10, stock_minimo=3)
    laptop = Producto.objects.create(codigo="L1", nombre="Laptop", categoria=cat,
                                     precio_base=Decimal("2000.00"), stock=2, stock_minimo=1)
    return mouse, laptop


@pytest.fixture
def invocador():
    return InvocadorPedidos()


@pytest.fixture
def pedido(invocador, productos, vendedor):
    mouse, laptop = productos
    return invocador.ejecutar(CrearPedidoComando([(mouse, 2), (laptop, 1)], usuario=vendedor))


def stock(producto):
    producto.refresh_from_db()
    return producto.stock


# ================= STATE =================

def test_pedido_nuevo_esta_en_estado_creado(pedido):
    assert isinstance(pedido.estado_actual, EstadoCreado)
    assert pedido.total() == Decimal("2100.00")


def test_procesar_cambia_a_procesado_y_descuenta_stock(invocador, pedido, productos):
    mouse, laptop = productos
    invocador.ejecutar(ProcesarPedidoComando(pedido))
    assert isinstance(pedido.estado_actual, EstadoProcesado)
    assert stock(mouse) == 8 and stock(laptop) == 1


def test_el_mismo_metodo_se_comporta_distinto_segun_el_estado(invocador, pedido):
    """Descuento: permitido en CREADO, rechazado en PROCESADO."""
    invocador.ejecutar(AplicarDescuentoComando(pedido, 10))
    invocador.ejecutar(ProcesarPedidoComando(pedido))
    with pytest.raises(TransicionInvalida):
        invocador.ejecutar(AplicarDescuentoComando(pedido, 5))


def test_cancelar_procesado_devuelve_stock(invocador, pedido, productos):
    mouse, _ = productos
    invocador.ejecutar(ProcesarPedidoComando(pedido))
    invocador.ejecutar(CancelarPedidoComando(pedido))
    assert isinstance(pedido.estado_actual, EstadoCancelado) and stock(mouse) == 10


def test_pedido_cancelado_no_acepta_ninguna_accion(invocador, pedido):
    invocador.ejecutar(CancelarPedidoComando(pedido))
    assert pedido.estado_actual.acciones == ()
    with pytest.raises(TransicionInvalida):
        invocador.ejecutar(ProcesarPedidoComando(pedido))


# ================= COMMAND =================

def test_cp07_cada_accion_queda_en_el_historial(invocador, pedido):
    invocador.ejecutar(AplicarDescuentoComando(pedido, 10))
    invocador.ejecutar(ProcesarPedidoComando(pedido))
    invocador.ejecutar(CancelarPedidoComando(pedido))
    comandos = list(pedido.historial.values_list("comando", flat=True))
    assert comandos == ["CREAR", "DESCUENTO", "PROCESAR", "CANCELAR"]


def test_descuento_calcula_total(invocador, pedido):
    invocador.ejecutar(AplicarDescuentoComando(pedido, 10))
    assert pedido.total() == Decimal("1890.00")


def test_descuento_fuera_de_rango_se_rechaza(invocador, pedido):
    with pytest.raises(ValueError):
        invocador.ejecutar(AplicarDescuentoComando(pedido, 80))


def test_cola_de_comandos_se_ejecuta_en_orden(invocador, pedido):
    invocador.encolar(AplicarDescuentoComando(pedido, 5))
    invocador.encolar(ProcesarPedidoComando(pedido))
    invocador.encolar(AplicarDescuentoComando(pedido, 5))          # fallará: ya está procesado
    assert invocador.pendientes == 3
    resultados = invocador.ejecutar_cola()
    assert [r.ok for r in resultados] == [True, True, False]
    assert invocador.pendientes == 0


def test_procesar_es_atomico_si_falta_stock(invocador, productos, vendedor):
    mouse, laptop = productos
    pedido = invocador.ejecutar(CrearPedidoComando([(mouse, 2), (laptop, 5)], usuario=vendedor))
    with pytest.raises(StockInsuficiente):
        invocador.ejecutar(ProcesarPedidoComando(pedido))
    pedido.refresh_from_db()
    assert pedido.estado == "CREADO" and stock(mouse) == 10   # no quedó a medias


def test_procesar_integra_con_observer(invocador, productos, vendedor):
    Usuario.objects.create_user("gerente", password="clave12345", rol=Rol.GERENTE)
    _, laptop = productos
    pedido = invocador.ejecutar(CrearPedidoComando([(laptop, 2)], usuario=vendedor))
    invocador.ejecutar(ProcesarPedidoComando(pedido))              # laptop 2 -> 0 (< mínimo 1)
    assert Notificacion.objects.filter(usuario__username="gerente").exists()


# ================= MEMENTO =================

def test_cp08_deshacer_descuento_restaura_estado_anterior(invocador, pedido):
    invocador.ejecutar(AplicarDescuentoComando(pedido, 20))
    invocador.deshacer_ultimo(pedido)
    assert pedido.descuento_porcentaje == Decimal("0")


def test_deshacer_cancelacion_vuelve_a_procesado_y_descuenta_stock(invocador, pedido, productos):
    mouse, _ = productos
    invocador.ejecutar(ProcesarPedidoComando(pedido))
    invocador.ejecutar(CancelarPedidoComando(pedido))
    assert stock(mouse) == 10
    invocador.deshacer_ultimo(pedido)
    assert pedido.estado == "PROCESADO" and stock(mouse) == 8      # stock consistente


def test_restaurar_a_un_punto_especifico_del_historial(invocador, pedido, productos):
    mouse, _ = productos
    invocador.ejecutar(AplicarDescuentoComando(pedido, 10))
    invocador.ejecutar(ProcesarPedidoComando(pedido))
    registro_procesar = pedido.historial.get(comando="PROCESAR")
    invocador.ejecutar(CancelarPedidoComando(pedido))
    invocador.restaurar(pedido, registro_procesar.id)               # antes de procesar
    assert pedido.estado == "CREADO" and pedido.descuento_porcentaje == Decimal("10")
    assert stock(mouse) == 10
    assert pedido.historial.filter(deshecho=True).count() == 2      # PROCESAR y CANCELAR


def test_memento_es_inmutable(pedido):
    memento = pedido.crear_memento()
    with pytest.raises(Exception):
        memento.estado = "CANCELADO"


def test_crear_no_se_puede_deshacer(invocador, pedido):
    with pytest.raises(NadaQueDeshacer):
        invocador.deshacer_ultimo(pedido)


# ================= API =================

@pytest.fixture
def api(vendedor):
    cliente = APIClient()
    cliente.force_authenticate(vendedor)
    return cliente


def test_api_flujo_completo(api, productos):
    mouse, _ = productos
    comprador = Usuario.objects.create_user("comprador", password="clave12345", rol=Rol.CLIENTE)
    r = api.post("/api/pedidos/", {"cliente_id": comprador.id, "items": [{"producto_id": mouse.id, "cantidad": 3}]},
                 format="json")
    assert r.status_code == 201 and r.data["acciones_permitidas"][0] == "agregar_item"
    pid = r.data["id"]
    r = api.post(f"/api/pedidos/{pid}/aplicar_descuento/", {"porcentaje": 10}, format="json")
    assert r.data["total"] == "135.00"
    r = api.post(f"/api/pedidos/{pid}/procesar/")
    assert r.data["estado"] == "PROCESADO" and r.data["acciones_permitidas"] == ["pagar", "cancelar"]
    r = api.post(f"/api/pedidos/{pid}/deshacer/")
    assert r.data["estado"] == "CREADO"
    assert len(api.get(f"/api/pedidos/{pid}/historial/").data) == 4


def test_api_accion_invalida_para_el_estado_devuelve_400(api, pedido):
    api.post(f"/api/pedidos/{pedido.id}/cancelar/")
    r = api.post(f"/api/pedidos/{pedido.id}/procesar/")
    assert r.status_code == 400 and "CANCELADO" in r.data["detail"]


def test_api_lote(api, pedido):
    r = api.post("/api/pedidos/lote/", {"acciones": [
        {"pedido_id": pedido.id, "accion": "aplicar_descuento", "porcentaje": 5},
        {"pedido_id": pedido.id, "accion": "procesar"}]}, format="json")
    assert [x["ok"] for x in r.data] == [True, True]


def test_api_cliente_no_puede_procesar_pedido_ajeno(productos, pedido):
    cliente = Usuario.objects.create_user("cli", password="clave12345", rol=Rol.CLIENTE)
    api = APIClient()
    api.force_authenticate(cliente)
    assert api.post(f"/api/pedidos/{pedido.id}/procesar/").status_code == 404   # ni siquiera lo ve
