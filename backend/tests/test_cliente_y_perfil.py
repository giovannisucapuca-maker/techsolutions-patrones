"""Pruebas del flujo de compra del cliente y del perfil de usuario."""
from decimal import Decimal

import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.catalogo.models import Categoria, Producto
from apps.usuarios.models import Rol, Usuario


@pytest.fixture
def producto(db):
    cat = Categoria.objects.create(nombre="Accesorios")
    return Producto.objects.create(codigo="M1", nombre="Mouse", categoria=cat,
                                   precio_base=Decimal("50.00"), stock=10, stock_minimo=2)


def api_de(username, rol):
    usuario = Usuario.objects.create_user(username, password="clave12345", rol=rol, first_name="Luis")
    api = APIClient()
    api.force_authenticate(usuario)
    return api, usuario


def crear_pedido(api, producto, cantidad=2):
    return api.post("/api/pedidos/", {"items": [{"producto_id": producto.id, "cantidad": cantidad}]},
                    format="json").data


# ---------- Flujo de compra del cliente ----------

def test_cliente_ve_solo_las_acciones_que_le_corresponden(producto):
    api, _ = api_de("cli", Rol.CLIENTE)
    pedido = crear_pedido(api, producto)
    assert pedido["acciones_usuario"] == ["procesar", "cancelar"]          # sin descuento ni agregar


def test_cliente_confirma_su_pedido(producto):
    api, _ = api_de("cli", Rol.CLIENTE)
    pedido = crear_pedido(api, producto)
    r = api.post(f"/api/pedidos/{pedido['id']}/procesar/")
    assert r.status_code == 200 and r.data["estado"] == "PROCESADO"
    assert r.data["acciones_usuario"] == ["pagar", "cancelar"]


def test_cliente_no_puede_aplicarse_descuento(producto):
    api, _ = api_de("cli", Rol.CLIENTE)
    pedido = crear_pedido(api, producto)
    r = api.post(f"/api/pedidos/{pedido['id']}/aplicar_descuento/", {"porcentaje": 50}, format="json")
    assert r.status_code == 403


def test_cliente_no_puede_tocar_pedidos_ajenos(producto):
    api_a, _ = api_de("cli_a", Rol.CLIENTE)
    api_b, _ = api_de("cli_b", Rol.CLIENTE)
    pedido = crear_pedido(api_a, producto)
    assert api_b.post(f"/api/pedidos/{pedido['id']}/procesar/").status_code == 404


def test_checkout_confirma_y_paga_en_un_paso(producto):
    api, _ = api_de("cli", Rol.CLIENTE)
    pedido = crear_pedido(api, producto)
    r = api.post(f"/api/pedidos/{pedido['id']}/checkout/", {"pasarela": "YAPE", "celular": "987654321"},
                 format="json")
    assert r.status_code == 200 and r.data["estado"] == "PAGADO"
    assert r.data["pago"]["comprobante"].startswith("B001-")
    producto.refresh_from_db()
    assert producto.stock == 8
    comandos = [h["comando"] for h in api.get(f"/api/pedidos/{pedido['id']}/historial/").data]
    assert comandos == ["CREAR", "PROCESAR", "PAGAR"]


def test_checkout_rechazado_deja_el_pedido_procesado_para_reintentar(producto):
    api, _ = api_de("cli", Rol.CLIENTE)
    pedido = crear_pedido(api, producto)
    r = api.post(f"/api/pedidos/{pedido['id']}/checkout/", {"pasarela": "YAPE", "celular": "1"}, format="json")
    assert r.status_code == 402 and r.data["pedido"]["estado"] == "PROCESADO"
    r = api.post(f"/api/pedidos/{pedido['id']}/checkout/", {"pasarela": "PLIN", "celular": "912345678"},
                 format="json")
    assert r.status_code == 200 and r.data["estado"] == "PAGADO"


def test_checkout_sin_stock_no_cobra(producto):
    api, _ = api_de("cli", Rol.CLIENTE)
    pedido = crear_pedido(api, producto, cantidad=10)
    producto.stock = 3
    producto.save()
    r = api.post(f"/api/pedidos/{pedido['id']}/checkout/", {"pasarela": "YAPE", "celular": "987654321"},
                 format="json")
    assert r.status_code == 400 and r.data["pedido"]["estado"] == "CREADO"


# ---------- Perfil ----------

def test_perfil_muestra_resumen_de_compras(producto):
    api, _ = api_de("cli", Rol.CLIENTE)
    pedido = crear_pedido(api, producto)
    api.post(f"/api/pedidos/{pedido['id']}/checkout/", {"pasarela": "YAPE", "celular": "987654321"}, format="json")
    crear_pedido(api, producto, 1)
    datos = api.get("/api/auth/perfil/").data
    assert datos["compras"] == {"pedidos": 2, "pagados": 1, "pendientes_de_pago": 1, "total_comprado": "100.00"}


def test_editar_perfil(db):
    api, usuario = api_de("cli", Rol.CLIENTE)
    r = api.patch("/api/auth/perfil/", {"first_name": "Luis", "last_name": "Ramos", "email": "luis@correo.com"},
                  format="json")
    usuario.refresh_from_db()
    assert r.status_code == 200 and usuario.get_full_name() == "Luis Ramos" and usuario.email == "luis@correo.com"


def test_editar_perfil_valida_correo_y_nombre(db):
    api, _ = api_de("cli", Rol.CLIENTE)
    assert api.patch("/api/auth/perfil/", {"email": "malo"}, format="json").status_code == 400
    assert api.patch("/api/auth/perfil/", {"first_name": "  "}, format="json").status_code == 400


def test_cambiar_clave_correctamente_renueva_el_token(db):
    usuario = Usuario.objects.create_user("cli", password="clave12345", rol=Rol.CLIENTE)
    viejo = Token.objects.create(user=usuario).key
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION=f"Token {viejo}")
    r = api.post("/api/auth/cambiar-clave/", {"actual": "clave12345", "nueva": "NuevaClave2026",
                                             "confirmacion": "NuevaClave2026"}, format="json")
    assert r.status_code == 200 and r.data["token"] != viejo
    usuario.refresh_from_db()
    assert usuario.check_password("NuevaClave2026")
    assert api.get("/api/auth/yo/").status_code == 401                     # el token viejo ya no sirve


@pytest.mark.parametrize("datos, mensaje", [
    ({"actual": "mala", "nueva": "NuevaClave2026", "confirmacion": "NuevaClave2026"}, "actual"),
    ({"actual": "clave12345", "nueva": "NuevaClave2026", "confirmacion": "Otra2026xx"}, "confirmación"),
    ({"actual": "clave12345", "nueva": "corta", "confirmacion": "corta"}, "8"),
])
def test_cambiar_clave_valida_los_datos(db, datos, mensaje):
    api, _ = api_de("cli", Rol.CLIENTE)
    r = api.post("/api/auth/cambiar-clave/", datos, format="json")
    assert r.status_code == 400 and mensaje in r.data["detail"]
