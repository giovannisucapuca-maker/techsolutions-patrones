"""Venta a nombre de un cliente (con responsable de venta) y búsqueda de clientes por DNI.
El servicio de DNI se prueba SIN internet: con la versión simulada o con un HTTP falso."""
from decimal import Decimal

import pytest
import requests
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.catalogo.models import Categoria, Producto
from apps.usuarios.consulta_dni import (ApiPeruAdapter, ConsultaDNISimulada, DecolectaAdapter, ErrorConsultaDNI,
                                         ProxyConsultaDNI, servicio_dni)
from apps.usuarios.models import Rol, Usuario


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()


@pytest.fixture
def producto(db):
    cat = Categoria.objects.create(nombre="Accesorios")
    return Producto.objects.create(codigo="M1", nombre="Mouse", categoria=cat,
                                   precio_base=Decimal("50.00"), stock=10, stock_minimo=2)


def api_de(username, rol, **extra):
    usuario = Usuario.objects.create_user(username, password="clave12345", rol=rol, **extra)
    api = APIClient()
    api.force_authenticate(usuario)
    return api, usuario


# ---------- Adapter de Decolecta (HTTP falso) ----------

class RespuestaFalsa:
    def __init__(self, codigo, datos=None):
        self.status_code, self._datos = codigo, datos or {}

    def json(self):
        return self._datos


class HttpFalso:
    def __init__(self, respuesta=None, error=None):
        self.respuesta, self.error, self.llamadas = respuesta, error, []

    def get(self, url, **kwargs):
        self.llamadas.append((url, kwargs))
        if self.error:
            raise self.error
        return self.respuesta

    post = get


DECOLECTA_OK = {"first_name": "ROXANA KARINA", "first_last_name": "DELGADO", "second_last_name": "HUAMANI",
                "full_name": "DELGADO HUAMANI ROXANA KARINA", "document_number": "46027897"}


def test_decolecta_traduce_la_respuesta_a_datos_persona():
    http = HttpFalso(RespuestaFalsa(200, DECOLECTA_OK))
    persona = DecolectaAdapter("TOKEN123", http).consultar("46027897")
    assert persona.nombres == "Roxana Karina" and persona.apellidos == "Delgado Huamani"
    url, kwargs = http.llamadas[0]
    assert url.endswith("/v1/reniec/dni") and kwargs["params"] == {"numero": "46027897"}
    assert kwargs["headers"]["Authorization"] == "Bearer TOKEN123"


def test_decolecta_dni_inexistente_devuelve_none():
    assert DecolectaAdapter("T", HttpFalso(RespuestaFalsa(404))).consultar("11111111") is None


@pytest.mark.parametrize("http", [HttpFalso(RespuestaFalsa(401)), HttpFalso(RespuestaFalsa(500)),
                                  HttpFalso(error=requests.ConnectionError("sin internet"))])
def test_decolecta_errores_del_servicio(http):
    with pytest.raises(ErrorConsultaDNI):
        DecolectaAdapter("T", http).consultar("46027897")


def test_proxy_guarda_en_cache_y_no_repite_la_consulta():
    http = HttpFalso(RespuestaFalsa(200, DECOLECTA_OK))
    proxy = ProxyConsultaDNI(DecolectaAdapter("T", http))
    assert proxy.consultar("46027897").nombres == proxy.consultar("46027897").nombres == "Roxana Karina"
    assert len(http.llamadas) == 1


# ---------- Adapter de APIPeru (segundo proveedor, misma interfaz) ----------

APIPERU_OK = {"success": True, "code": "found", "data": {"numero": "44556677", "nombres": "JUAN CARLOS",
              "apellido_paterno": "PEREZ", "apellido_materno": "GARCIA", "nombre_completo": "PEREZ GARCIA JUAN CARLOS"}}


def test_apiperu_traduce_su_formato_al_mismo_datos_persona():
    http = HttpFalso(RespuestaFalsa(200, APIPERU_OK))
    persona = ApiPeruAdapter("T2", http).consultar("44556677")
    assert persona.nombres == "Juan Carlos" and persona.apellidos == "Perez Garcia"
    url, kwargs = http.llamadas[0]
    assert url == "https://apiperu.dev/api/dni" and kwargs["json"] == {"dni": "44556677"}
    assert kwargs["headers"]["Authorization"] == "Bearer T2"


def test_apiperu_dni_inexistente_y_errores():
    no_existe = {"success": False, "code": "document_not_found", "message": "El DNI no existe"}
    assert ApiPeruAdapter("T", HttpFalso(RespuestaFalsa(404, no_existe))).consultar("11111111") is None
    with pytest.raises(ErrorConsultaDNI):
        ApiPeruAdapter("T", HttpFalso(RespuestaFalsa(503))).consultar("44556677")


@pytest.mark.parametrize("proveedor, decolecta, apiperu, esperado", [
    ("", "", "", ConsultaDNISimulada),
    ("", "D", "", DecolectaAdapter),
    ("", "", "A", ApiPeruAdapter),
    ("apiperu", "D", "A", ApiPeruAdapter),
    ("decolecta", "D", "A", DecolectaAdapter),
])
def test_la_fabrica_elige_el_adaptador_segun_el_env(settings, proveedor, decolecta, apiperu, esperado):
    settings.DNI_PROVEEDOR, settings.DECOLECTA_TOKEN, settings.APIPERU_TOKEN = proveedor, decolecta, apiperu
    servicio = servicio_dni()
    assert isinstance(servicio, ProxyConsultaDNI) and isinstance(servicio.real, esperado)


def test_sin_token_se_usa_el_servicio_simulado(settings):
    settings.DECOLECTA_TOKEN = ""
    settings.APIPERU_TOKEN = ""
    servicio = servicio_dni()
    assert servicio.fuente == ConsultaDNISimulada.fuente
    assert servicio.consultar("70000002").apellidos == "Torres Huamán"


# ---------- API de clientes ----------

def test_buscar_dni_de_persona_nueva_y_registrarla(db, settings):
    settings.DECOLECTA_TOKEN = ""
    api, _ = api_de("ven", Rol.VENDEDOR)
    r = api.get("/api/clientes/dni/70000002/")
    assert r.status_code == 200 and r.data["registrado"] is False
    assert r.data["persona"]["nombre_completo"] == "María Elena Torres Huamán"
    r = api.post("/api/clientes/", {"dni": "70000002", "email": "maria@correo.com"}, format="json")
    assert r.status_code == 201 and r.data["nombre"] == "María Elena Torres Huamán"
    nuevo = Usuario.objects.get(dni="70000002")
    assert nuevo.rol == Rol.CLIENTE and not nuevo.has_usable_password()
    # Una segunda búsqueda ya lo encuentra registrado
    assert api.get("/api/clientes/dni/70000002/").data["registrado"] is True
    assert api.post("/api/clientes/", {"dni": "70000002"}, format="json").status_code == 400   # duplicado


def test_dni_invalido_o_no_encontrado(db, settings):
    settings.DECOLECTA_TOKEN = ""
    api, _ = api_de("ven", Rol.VENDEDOR)
    assert api.get("/api/clientes/dni/123/").status_code == 400
    assert api.get("/api/clientes/dni/99999999/").status_code == 404


def test_dni_de_un_empleado_no_se_usa_como_cliente(db):
    api, _ = api_de("ven", Rol.VENDEDOR, dni="40000000")
    assert api.get("/api/clientes/dni/40000000/").status_code == 400


def test_el_cliente_no_puede_buscar_dnis_ni_listar_clientes(db):
    api, _ = api_de("cli", Rol.CLIENTE)
    assert api.get("/api/clientes/dni/70000002/").status_code == 403
    assert api.get("/api/clientes/").status_code == 403


def test_listar_clientes_por_nombre_o_dni(db):
    api, _ = api_de("ven", Rol.VENDEDOR)
    Usuario.objects.create_user("rosa", rol=Rol.CLIENTE, first_name="Rosa", last_name="Castillo", dni="70000004")
    Usuario.objects.create_user("otro_vendedor", rol=Rol.VENDEDOR, first_name="Rosa")
    assert [c["dni"] for c in api.get("/api/clientes/?q=Rosa").data] == ["70000004"]    # solo clientes
    assert len(api.get("/api/clientes/?q=7000").data) == 1


# ---------- Venta a nombre del cliente ----------

def test_vendedor_vende_a_un_cliente_y_queda_como_responsable(producto):
    api_v, _ = api_de("ven", Rol.VENDEDOR, first_name="Valeria", last_name="Ventas")
    api_c, cliente = api_de("rosa", Rol.CLIENTE, first_name="Rosa", last_name="Castillo", dni="70000004")
    r = api_v.post("/api/pedidos/", {"cliente_id": cliente.id, "items": [{"producto_id": producto.id, "cantidad": 1}]},
                   format="json")
    assert r.status_code == 201
    assert r.data["cliente"] == "Rosa Castillo" and r.data["cliente_dni"] == "70000004"
    assert r.data["responsable"] == "Valeria Ventas"
    # El cliente ve ese pedido en "Mis pedidos" y puede pagarlo
    assert [p["id"] for p in api_c.get("/api/pedidos/").data] == [r.data["id"]]
    pagado = api_c.post(f"/api/pedidos/{r.data['id']}/checkout/", {"pasarela": "YAPE", "celular": "987654321"},
                        format="json")
    assert pagado.status_code == 200 and pagado.data["estado"] == "PAGADO"


def test_el_personal_debe_indicar_un_cliente_valido(producto):
    api, vendedor = api_de("ven", Rol.VENDEDOR)
    items = [{"producto_id": producto.id, "cantidad": 1}]
    assert api.post("/api/pedidos/", {"items": items}, format="json").status_code == 400
    assert api.post("/api/pedidos/", {"cliente_id": vendedor.id, "items": items}, format="json").status_code == 400


def test_compra_en_linea_del_cliente_no_tiene_responsable(producto):
    api, otro = api_de("cli", Rol.CLIENTE, first_name="Luis")
    r = api.post("/api/pedidos/", {"cliente_id": 999, "items": [{"producto_id": producto.id, "cantidad": 1}]},
                 format="json")
    assert r.status_code == 201 and r.data["cliente"] == "Luis" and r.data["responsable"] is None  # cliente_id se ignora
