"""Pruebas del patrón Iterator: catálogo con filtros y paginación (RF11, RF12)."""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalogo.iteradores import ColeccionProductos, FiltroCatalogo, IteradorCatalogo
from apps.catalogo.models import Categoria, Producto
from apps.precios.servicios import ServicioPrecios
from apps.usuarios.models import Rol, Usuario


@pytest.fixture
def catalogo(db):
    """15 productos: 10 accesorios (uno sin stock) y 5 de cómputo."""
    acc = Categoria.objects.create(nombre="Accesorios")
    comp = Categoria.objects.create(nombre="Cómputo")
    for i in range(1, 11):
        Producto.objects.create(codigo=f"A{i:02d}", nombre=f"Mouse modelo {i:02d}", categoria=acc,
                                precio_base=Decimal(10 * i), stock=0 if i == 1 else 20, stock_minimo=2)
    for i in range(1, 6):
        Producto.objects.create(codigo=f"C{i:02d}", nombre=f"Laptop serie {i}", categoria=comp,
                                precio_base=Decimal(1000 * i), stock=5, stock_minimo=1)
    return acc, comp


# ---------- Paginación (RF11) ----------

def test_cp11_paginas_correctas(catalogo):
    iterador = ColeccionProductos().crear_iterador(tamano_pagina=6)
    assert iterador.total_productos == 15 and iterador.total_paginas == 3
    assert len(iterador.siguiente().productos) == 6
    assert len(iterador.siguiente().productos) == 6
    ultima = iterador.siguiente()
    assert len(ultima.productos) == 3 and not ultima.tiene_siguiente


def test_no_se_puede_avanzar_despues_de_la_ultima_pagina(catalogo):
    iterador = ColeccionProductos().crear_iterador(tamano_pagina=10)
    iterador.ir_a_pagina(2)
    with pytest.raises(StopIteration):
        iterador.siguiente()


def test_anterior_regresa_de_pagina(catalogo):
    iterador = ColeccionProductos().crear_iterador(tamano_pagina=5)
    iterador.ir_a_pagina(3)
    assert iterador.anterior().numero == 2


def test_pagina_fuera_de_rango_se_ajusta(catalogo):
    assert ColeccionProductos().crear_iterador(tamano_pagina=5).ir_a_pagina(99).numero == 3


def test_recorrido_elemento_por_elemento_con_for(catalogo):
    codigos = [p.codigo for p in ColeccionProductos().crear_iterador(tamano_pagina=4)]
    assert len(codigos) == 15 and len(set(codigos)) == 15        # todos, sin repetir


# ---------- Filtros (RF11) ----------

def test_filtro_por_texto(catalogo):
    iterador = ColeccionProductos().crear_iterador(FiltroCatalogo(texto="laptop"))
    assert iterador.total_productos == 5


def test_filtro_por_categoria_y_rango_de_precio(catalogo):
    acc, _ = catalogo
    filtro = FiltroCatalogo(categoria_id=acc.id, precio_min=Decimal("30"), precio_max=Decimal("60"))
    precios = [p.precio_base for p in ColeccionProductos().crear_iterador(filtro)]
    assert precios == [Decimal("30"), Decimal("40"), Decimal("50"), Decimal("60")]


def test_filtro_solo_disponibles(catalogo):
    iterador = ColeccionProductos().crear_iterador(FiltroCatalogo(solo_disponibles=True))
    assert iterador.total_productos == 14


def test_cp12_sin_coincidencias_devuelve_pagina_vacia(catalogo):
    pagina = ColeccionProductos().crear_iterador(FiltroCatalogo(texto="zzz")).ir_a_pagina(1)
    assert pagina.productos == [] and pagina.total_paginas == 1


# ---------- Orden y encapsulamiento (RF12) ----------

def test_orden_por_precio_descendente(catalogo):
    primera = ColeccionProductos().crear_iterador(FiltroCatalogo(orden="-precio")).ir_a_pagina(1)
    assert primera.productos[0].codigo == "C05"


def test_cp12_la_coleccion_interna_no_se_expone(catalogo):
    coleccion = ColeccionProductos()
    iterador = coleccion.crear_iterador()
    assert not hasattr(coleccion, "productos") and not hasattr(coleccion, "__productos")
    assert not hasattr(iterador, "consulta") and not hasattr(iterador, "__consulta")
    assert isinstance(iterador, IteradorCatalogo)


def test_solo_consulta_la_pagina_pedida(catalogo, django_assert_max_num_queries):
    """Eficiencia: 1 consulta para contar + 1 para traer la página, no todo el catálogo."""
    iterador = ColeccionProductos().crear_iterador(tamano_pagina=5)
    with django_assert_max_num_queries(2):
        iterador.ir_a_pagina(2)


def test_tamano_de_pagina_invalido(catalogo):
    with pytest.raises(ValueError):
        ColeccionProductos().crear_iterador(tamano_pagina=500)


# ---------- API (integración con Strategy) ----------

@pytest.fixture
def api(db):
    cliente = APIClient()
    cliente.force_authenticate(Usuario.objects.create_user("cli", password="clave12345", rol=Rol.CLIENTE))
    return cliente


def test_api_catalogo_paginado_y_filtrado(api, catalogo):
    r = api.get("/api/catalogo/productos/?q=mouse&orden=precio&pagina=2&tamano=4")
    assert r.status_code == 200
    assert r.data["pagina"] == 2 and r.data["total_paginas"] == 3 and r.data["tiene_anterior"]
    assert [p["codigo"] for p in r.data["productos"]] == ["A05", "A06", "A07", "A08"]


def test_api_muestra_precio_final_segun_estrategia(api, catalogo):
    ServicioPrecios.cambiar_estrategia("DESCUENTO", porcentaje_descuento=Decimal("10"))
    r = api.get("/api/catalogo/productos/?q=C01")
    producto = r.data["productos"][0]
    assert producto["precio_base"] == "1000.00" and producto["precio_final"] == "900.00"


def test_api_parametros_invalidos(api, catalogo):
    assert api.get("/api/catalogo/productos/?precio_min=abc").status_code == 400
