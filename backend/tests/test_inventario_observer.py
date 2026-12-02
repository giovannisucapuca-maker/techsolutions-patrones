"""Pruebas del patrón Observer: alertas de stock bajo (RF5) y mínimo configurable (RF6)."""
import pytest
from rest_framework.test import APIClient

from apps.catalogo.models import Categoria, Producto
from apps.inventario.models import MovimientoInventario, Notificacion
from apps.inventario.observador import Observador, SujetoInventario, crear_sujeto_por_defecto
from apps.inventario.servicios import ServicioInventario, StockInsuficiente
from apps.usuarios.models import Rol, Usuario


@pytest.fixture
def usuarios(db):
    return {rol: Usuario.objects.create_user(f"u_{rol}", password="clave12345", rol=rol)
            for rol in [Rol.GERENTE, Rol.COMPRAS, Rol.CONTADOR, Rol.VENDEDOR, Rol.ADMINISTRADOR]}


@pytest.fixture
def producto(db):
    cat = Categoria.objects.create(nombre="Accesorios")
    return Producto.objects.create(codigo="T1", nombre="Teclado", categoria=cat,
                                   precio_base=100, stock=10, stock_minimo=5)


class ObservadorEspia(Observador):
    """Observador de prueba: solo guarda los eventos que recibe."""
    def __init__(self):
        self.eventos = []

    def actualizar(self, evento):
        self.eventos.append(evento)


# ---------- Estructura del patrón ----------

def test_sujeto_notifica_a_todos_sus_observadores(producto):
    sujeto, a, b = SujetoInventario(), ObservadorEspia(), ObservadorEspia()
    sujeto.suscribir(a)
    sujeto.suscribir(b)
    ServicioInventario(sujeto).registrar_salida(producto, 1)
    assert len(a.eventos) == 1 and len(b.eventos) == 1


def test_observador_desuscrito_ya_no_recibe_eventos(producto):
    sujeto, espia = SujetoInventario(), ObservadorEspia()
    sujeto.suscribir(espia)
    sujeto.desuscribir(espia)
    ServicioInventario(sujeto).registrar_salida(producto, 1)
    assert espia.eventos == []


def test_sujeto_por_defecto_tiene_dos_observadores():
    assert len(crear_sujeto_por_defecto().observadores) == 2


# ---------- RF5: alertas a Gerente y Compras ----------

def test_cp05_stock_bajo_el_minimo_notifica_a_gerente_y_compras(usuarios, producto):
    ServicioInventario().registrar_salida(producto, 6, usuarios[Rol.VENDEDOR])   # 10 -> 4
    destinatarios = set(Notificacion.objects.values_list("usuario__rol", flat=True))
    assert destinatarios == {Rol.GERENTE, Rol.COMPRAS}


def test_cp06_stock_igual_o_mayor_al_minimo_no_genera_alerta(usuarios, producto):
    ServicioInventario().registrar_salida(producto, 5)                           # 10 -> 5
    assert Notificacion.objects.count() == 0


def test_no_se_repite_la_alerta_si_ya_estaba_bajo_el_minimo(usuarios, producto):
    servicio = ServicioInventario()
    servicio.registrar_salida(producto, 6)                                       # 10 -> 4 alerta
    servicio.registrar_salida(producto, 1)                                       # 4 -> 3 sin alerta
    assert Notificacion.objects.count() == 2   # 1 para Gerente + 1 para Compras


def test_rf6_subir_el_minimo_por_encima_del_stock_dispara_alerta(usuarios, producto):
    ServicioInventario().configurar_minimo(producto, 15)                         # stock 10 < 15
    assert Notificacion.objects.count() == 2


def test_cada_movimiento_queda_en_el_historial(producto):
    servicio = ServicioInventario()
    servicio.registrar_salida(producto, 3)
    servicio.registrar_entrada(producto, 8)
    tipos = list(MovimientoInventario.objects.order_by("fecha").values_list("tipo", flat=True))
    assert tipos == ["SALIDA", "ENTRADA"]
    producto.refresh_from_db()
    assert producto.stock == 15


def test_no_se_puede_vender_mas_del_stock(producto):
    with pytest.raises(StockInsuficiente):
        ServicioInventario().registrar_salida(producto, 99)


# ---------- API ----------

def test_api_compras_configura_minimo(usuarios, producto):
    api = APIClient()
    api.force_authenticate(usuarios[Rol.COMPRAS])
    r = api.patch(f"/api/inventario/productos/{producto.id}/minimo/", {"stock_minimo": 12}, format="json")
    assert r.status_code == 200 and r.data["bajo_minimo"] is True


def test_api_vendedor_no_puede_configurar_minimo(usuarios, producto):
    api = APIClient()
    api.force_authenticate(usuarios[Rol.VENDEDOR])
    r = api.patch(f"/api/inventario/productos/{producto.id}/minimo/", {"stock_minimo": 12}, format="json")
    assert r.status_code == 403


def test_api_gerente_ve_sus_notificaciones_y_las_marca_leidas(usuarios, producto):
    ServicioInventario().registrar_salida(producto, 8)
    api = APIClient()
    api.force_authenticate(usuarios[Rol.GERENTE])
    notis = api.get("/api/inventario/notificaciones/?no_leidas=1").data
    assert len(notis) == 1 and "Teclado" in notis[0]["mensaje"]
    api.post(f"/api/inventario/notificaciones/{notis[0]['id']}/leer/")
    assert api.get("/api/inventario/notificaciones/?no_leidas=1").data == []
