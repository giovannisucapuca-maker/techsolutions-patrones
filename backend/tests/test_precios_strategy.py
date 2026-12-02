"""Pruebas del patrón Strategy: políticas de precios (RF9) y su configuración (RF10)."""
from datetime import date
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalogo.models import Categoria, Producto
from apps.pedidos.comandos import CrearPedidoComando
from apps.pedidos.invocador import InvocadorPedidos
from apps.precios.estrategias import (REGISTRO, CalculadoraPrecios, EstrategiaPrecio, PrecioDescuentoPorcentual,
                                      PrecioDinamico, PrecioEstandar, registrar_estrategia)
from apps.precios.servicios import ServicioPrecios
from apps.usuarios.models import Rol, Usuario

MARZO, DICIEMBRE = date(2026, 3, 10), date(2026, 12, 10)


@pytest.fixture
def producto(db):
    cat = Categoria.objects.create(nombre="Cómputo")
    return Producto.objects.create(codigo="P1", nombre="Monitor", categoria=cat,
                                   precio_base=Decimal("100.00"), stock=50, stock_minimo=5)


# ---------- Las tres estrategias (RF9) ----------

def test_cp09_precio_estandar(producto):
    assert CalculadoraPrecios(PrecioEstandar()).precio(producto) == Decimal("100.00")


def test_cp09_precio_con_descuento_porcentual(producto):
    assert CalculadoraPrecios(PrecioDescuentoPorcentual(15)).precio(producto) == Decimal("85.00")


def test_cp09_dinamico_sin_ajustes(producto):
    assert PrecioDinamico(fecha=MARZO).calcular(producto) == Decimal("100.00")


def test_cp09_dinamico_por_temporada(producto):
    assert PrecioDinamico(fecha=DICIEMBRE).calcular(producto) == Decimal("115.00")


def test_cp09_dinamico_por_demanda_y_temporada(producto):
    producto.stock = 8                                   # 8 <= 5*2 -> demanda alta
    estrategia = PrecioDinamico(fecha=DICIEMBRE)
    assert estrategia.calcular(producto) == Decimal("125.00")
    assert "demanda" in estrategia.detalle(producto) and "temporada" in estrategia.detalle(producto)


def test_descuento_invalido_se_rechaza():
    with pytest.raises(ValueError):
        PrecioDescuentoPorcentual(150)


# ---------- Contexto intercambiable ----------

def test_el_contexto_cambia_de_estrategia_en_tiempo_de_ejecucion(producto):
    calculadora = CalculadoraPrecios(PrecioEstandar())
    antes = calculadora.precio(producto)
    calculadora.cambiar_estrategia(PrecioDescuentoPorcentual(20))
    assert antes == Decimal("100.00") and calculadora.precio(producto) == Decimal("80.00")


def test_nueva_estrategia_sin_modificar_el_contexto(producto):
    @registrar_estrategia
    class PrecioMayorista(EstrategiaPrecio):
        codigo, nombre = "MAYORISTA", "Precio mayorista"

        def __init__(self, **_):
            pass

        def calcular(self, p):
            return p.precio_base * Decimal("0.7")

    try:
        assert CalculadoraPrecios(PrecioMayorista()).precio(producto) == Decimal("70.00")
    finally:
        REGISTRO.pop("MAYORISTA")


# ---------- Configuración (RF10) e integración ----------

def test_cp10_cambiar_estrategia_afecta_los_calculos_posteriores(producto):
    assert ServicioPrecios.precio_de(producto) == Decimal("100.00")
    ServicioPrecios.cambiar_estrategia("DESCUENTO", porcentaje_descuento=Decimal("25"))
    assert ServicioPrecios.precio_de(producto) == Decimal("75.00")


def test_estrategia_desconocida_no_se_guarda(producto):
    with pytest.raises(ValueError):
        ServicioPrecios.cambiar_estrategia("REGALADO")
    assert ServicioPrecios.precio_de(producto) == Decimal("100.00")


def test_pedido_nuevo_usa_la_estrategia_vigente(producto):
    ServicioPrecios.cambiar_estrategia("DESCUENTO", porcentaje_descuento=Decimal("10"))
    pedido = InvocadorPedidos().ejecutar(CrearPedidoComando([(producto, 2)]))
    assert pedido.items.first().precio_unitario == Decimal("90.00")
    assert pedido.total() == Decimal("180.00")


def test_simular_compara_las_tres_estrategias(producto):
    resultado = ServicioPrecios.simular(producto, fecha=MARZO)
    assert {r["estrategia"] for r in resultado} == {"ESTANDAR", "DESCUENTO", "DINAMICO"}


# ---------- API ----------

def crear_api(rol):
    api = APIClient()
    api.force_authenticate(Usuario.objects.create_user(f"u_{rol}", password="clave12345", rol=rol))
    return api


def test_api_admin_cambia_estrategia(producto):
    r = crear_api(Rol.ADMINISTRADOR).put("/api/precios/configuracion/",
                                         {"estrategia": "dinamico", "recargo_temporada": 20}, format="json")
    assert r.status_code == 200 and r.data["estrategia"] == "DINAMICO"
    assert r.data["recargo_temporada"] == "20.00"


def test_api_vendedor_no_puede_cambiar_estrategia(producto):
    r = crear_api(Rol.VENDEDOR).put("/api/precios/configuracion/", {"estrategia": "DESCUENTO"}, format="json")
    assert r.status_code == 403


def test_api_simular(producto):
    r = crear_api(Rol.VENDEDOR).get(f"/api/precios/simular/{producto.id}/")
    assert r.status_code == 200 and len(r.data["estrategias"]) == 3
