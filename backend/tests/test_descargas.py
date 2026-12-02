"""Pruebas de las descargas: boleta PDF del pedido y reportes en PDF / Excel."""
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook
from rest_framework.test import APIClient

from apps.catalogo.models import Categoria, Producto
from apps.reportes.models import AccesoReporte
from apps.usuarios.models import Rol, Usuario


@pytest.fixture
def producto(db):
    cat = Categoria.objects.create(nombre="Accesorios")
    return Producto.objects.create(codigo="M1", nombre="Mouse inalámbrico", categoria=cat,
                                   precio_base=Decimal("50.00"), stock=10, stock_minimo=2)


def api_de(username, rol):
    usuario = Usuario.objects.create_user(username, password="clave12345", rol=rol, first_name=username)
    api = APIClient()
    api.force_authenticate(usuario)
    return api


def comprador():
    return Usuario.objects.create_user("comprador", password="clave12345", rol=Rol.CLIENTE,
                                       first_name="Rosa", last_name="Castillo", dni="70000004")


def pedido_pagado(api, producto, cliente=None):
    datos = {"items": [{"producto_id": producto.id, "cantidad": 2}]}
    if cliente:                                   # venta registrada por el personal a nombre del cliente
        datos["cliente_id"] = cliente.id
    p = api.post("/api/pedidos/", datos, format="json").data
    return api.post(f"/api/pedidos/{p['id']}/checkout/", {"pasarela": "YAPE", "celular": "987654321"},
                    format="json").data


# ---------- Boleta ----------

def test_cliente_descarga_la_boleta_de_su_pedido_pagado(producto):
    api = api_de("cli", Rol.CLIENTE)
    pedido = pedido_pagado(api, producto)
    r = api.get(f"/api/pedidos/{pedido['id']}/boleta/")
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")
    assert f'boleta_{pedido["pago"]["comprobante"]}.pdf' in r["Content-Disposition"]


def test_no_hay_boleta_si_el_pedido_no_esta_pagado(producto):
    api = api_de("cli", Rol.CLIENTE)
    p = api.post("/api/pedidos/", {"items": [{"producto_id": producto.id, "cantidad": 1}]}, format="json").data
    assert api.get(f"/api/pedidos/{p['id']}/boleta/").status_code == 400


def test_cliente_no_descarga_boletas_ajenas(producto):
    pedido = pedido_pagado(api_de("cli_a", Rol.CLIENTE), producto)
    assert api_de("cli_b", Rol.CLIENTE).get(f"/api/pedidos/{pedido['id']}/boleta/").status_code == 404


def test_vendedor_descarga_boleta_de_cualquier_pedido(producto):
    pedido = pedido_pagado(api_de("cli", Rol.CLIENTE), producto)
    assert api_de("ven", Rol.VENDEDOR).get(f"/api/pedidos/{pedido['id']}/boleta/").status_code == 200


# ---------- Reportes con detalle de pagos y descargas ----------

def test_reporte_de_ventas_incluye_el_detalle_de_pagos(producto):
    pedido = pedido_pagado(api_de("ven", Rol.VENDEDOR), producto, comprador())
    r = api_de("ger", Rol.GERENTE).get("/api/reportes/ventas/?dias=30&refrescar=1").data
    pago = r["pagos"][0]
    assert pago["pedido"] == pedido["codigo"] and pago["estado"] == "APROBADO" and pago["monto"] == "100.00"
    assert pago["usuario"].startswith("ven")
    assert pago["cliente"] == "Rosa Castillo" and pago["cliente_dni"] == "70000004" and pago["responsable"] == "ven"
    assert r["por_responsable"] == [{"responsable": "ven", "ventas": 1, "total": "100.00"}]


def test_gerente_descarga_reporte_en_pdf(producto):
    pedido_pagado(api_de("ven", Rol.VENDEDOR), producto, comprador())
    r = api_de("ger", Rol.GERENTE).get("/api/reportes/ventas/exportar/?dias=30&formato=pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert "reporte_ventas_" in r["Content-Disposition"]


def test_contador_descarga_reporte_en_excel_con_los_pagos(producto):
    pedido = pedido_pagado(api_de("ven", Rol.VENDEDOR), producto, comprador())
    r = api_de("con", Rol.CONTADOR).get("/api/reportes/ventas/exportar/?dias=30&formato=xlsx")
    assert r.status_code == 200
    libro = load_workbook(BytesIO(r.content))
    assert {"Resumen", "Ventas por pasarela", "Ventas por responsable", "Detalle de pagos"} <= set(libro.sheetnames)
    valores = [c.value for fila in libro["Detalle de pagos"].iter_rows() for c in fila]
    assert pedido["codigo"] in valores


def test_inventario_tambien_se_exporta(producto):
    r = api_de("ger", Rol.GERENTE).get("/api/reportes/inventario/exportar/?formato=xlsx")
    assert r.status_code == 200 and "Productos bajo el mínimo" in load_workbook(BytesIO(r.content)).sheetnames


def test_descarga_protegida_por_el_proxy_y_auditada(db):
    r = api_de("ven", Rol.VENDEDOR).get("/api/reportes/ventas/exportar/?formato=pdf")
    assert r.status_code == 403
    assert AccesoReporte.objects.filter(permitido=False, tipo="ventas").exists()


def test_formato_no_soportado(db):
    assert api_de("ger", Rol.GERENTE).get("/api/reportes/ventas/exportar/?formato=doc").status_code == 400
