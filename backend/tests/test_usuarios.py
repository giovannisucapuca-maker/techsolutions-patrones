import pytest

from apps.usuarios.models import Rol, Usuario


@pytest.mark.django_db
@pytest.mark.parametrize("rol, esperado", [
    (Rol.GERENTE, True), (Rol.CONTADOR, True),
    (Rol.VENDEDOR, False), (Rol.COMPRAS, False), (Rol.CLIENTE, False),
])
def test_rf4_solo_gerente_y_contador_ven_reportes(rol, esperado):
    usuario = Usuario.objects.create_user("u1", password="clave12345", rol=rol)
    assert usuario.puede_ver_reportes_completos() is esperado


@pytest.mark.django_db
@pytest.mark.parametrize("rol, esperado", [
    (Rol.GERENTE, True), (Rol.COMPRAS, True),
    (Rol.CONTADOR, False), (Rol.VENDEDOR, False),
])
def test_rf5_gerente_y_compras_reciben_alertas(rol, esperado):
    usuario = Usuario.objects.create_user("u1", password="clave12345", rol=rol)
    assert usuario.recibe_alertas_stock() is esperado
