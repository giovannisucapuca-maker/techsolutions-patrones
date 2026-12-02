"""Pruebas del patrón Proxy: protección, carga perezosa, caché y auditoría (RF3, RF4)."""
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.pagos.servicios import ServicioPagos
from apps.reportes.models import AccesoReporte
from apps.reportes.servicios import AccesoDenegado, ProxyReportes, ServicioReportesReal
from apps.usuarios.models import Rol, Usuario


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()
    yield
    cache.clear()


def crear_usuario(rol):
    return Usuario.objects.create_user(f"u_{rol}", password="clave12345", rol=rol)


# ---------- Protección (RF3 / RF4) ----------

@pytest.mark.django_db
@pytest.mark.parametrize("rol", [Rol.GERENTE, Rol.CONTADOR])
def test_cp03_gerente_y_contador_acceden(rol):
    reporte = ProxyReportes().generar("ventas", 30, crear_usuario(rol))
    assert "total_ventas" in reporte


@pytest.mark.django_db
@pytest.mark.parametrize("rol", [Rol.VENDEDOR, Rol.COMPRAS, Rol.CLIENTE, Rol.ADMINISTRADOR])
def test_cp04_otros_roles_son_rechazados(rol):
    with pytest.raises(AccesoDenegado):
        ProxyReportes().generar("ventas", 30, crear_usuario(rol))


@pytest.mark.django_db
def test_acceso_denegado_queda_auditado():
    with pytest.raises(AccesoDenegado):
        ProxyReportes().generar("inventario", 30, crear_usuario(Rol.VENDEDOR))
    assert AccesoReporte.objects.filter(permitido=False, tipo="inventario").count() == 1


# ---------- Carga perezosa ----------

@pytest.mark.django_db
def test_servicio_real_no_se_crea_si_el_acceso_es_denegado():
    proxy = ProxyReportes()
    with pytest.raises(AccesoDenegado):
        proxy.generar("ventas", 30, crear_usuario(Rol.CLIENTE))
    assert proxy._servicio_real is None


@pytest.mark.django_db
def test_servicio_real_se_crea_recien_al_primer_acceso_autorizado():
    proxy = ProxyReportes()
    assert proxy._servicio_real is None
    proxy.generar("ventas", 30, crear_usuario(Rol.GERENTE))
    assert isinstance(proxy._servicio_real, ServicioReportesReal)


# ---------- Caché ----------

@pytest.mark.django_db
def test_segunda_consulta_sale_de_cache_sin_recalcular():
    proxy, gerente = ProxyReportes(), crear_usuario(Rol.GERENTE)
    with patch.object(ServicioReportesReal, "generar", wraps=ServicioReportesReal().generar) as espia:
        primero = proxy.generar("ventas", 30, gerente)
        segundo = proxy.generar("ventas", 30, gerente)
    assert espia.call_count == 1
    assert primero["desde_cache"] is False and segundo["desde_cache"] is True


@pytest.mark.django_db
def test_refrescar_ignora_la_cache():
    proxy, gerente = ProxyReportes(), crear_usuario(Rol.GERENTE)
    proxy.generar("ventas", 30, gerente)
    assert proxy.generar("ventas", 30, gerente, refrescar=True)["desde_cache"] is False


@pytest.mark.django_db
def test_nuevo_pago_invalida_la_cache():
    proxy, gerente = ProxyReportes(), crear_usuario(Rol.GERENTE)
    assert proxy.generar("ventas", 30, gerente)["total_ventas"] == "0.00"
    ServicioPagos.procesar_pago("YAPE", "PED-1", Decimal("100"), {"celular": "987654321"})
    reporte = proxy.generar("ventas", 30, gerente)
    assert reporte["desde_cache"] is False and reporte["total_ventas"] == "100.00"


# ---------- API ----------

@pytest.mark.django_db
def test_api_vendedor_recibe_403():
    api = APIClient()
    api.force_authenticate(crear_usuario(Rol.VENDEDOR))
    assert api.get("/api/reportes/ventas/").status_code == 403


@pytest.mark.django_db
def test_api_contador_obtiene_reporte_inventario():
    api = APIClient()
    api.force_authenticate(crear_usuario(Rol.CONTADOR))
    r = api.get("/api/reportes/inventario/")
    assert r.status_code == 200 and "valor_total" in r.data


@pytest.mark.django_db
def test_api_sin_login_recibe_401():
    assert APIClient().get("/api/reportes/ventas/").status_code == 401
