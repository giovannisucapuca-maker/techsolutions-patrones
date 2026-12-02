"""Pruebas del login por token que usa el frontend."""
import pytest
from rest_framework.test import APIClient

from apps.usuarios.models import Rol, Usuario


@pytest.fixture
def gerente(db):
    return Usuario.objects.create_user("gerente", password="demo12345", rol=Rol.GERENTE)


def test_login_correcto_devuelve_token_y_permisos(gerente):
    r = APIClient().post("/api/auth/login/", {"username": "gerente", "password": "demo12345"}, format="json")
    assert r.status_code == 200 and r.data["token"]
    assert r.data["usuario"]["permisos"]["ver_reportes"] is True


def test_login_con_clave_incorrecta(gerente):
    r = APIClient().post("/api/auth/login/", {"username": "gerente", "password": "mala"}, format="json")
    assert r.status_code == 400


def test_token_permite_consultar_la_api_y_logout_lo_invalida(gerente):
    api = APIClient()
    token = api.post("/api/auth/login/", {"username": "gerente", "password": "demo12345"},
                     format="json").data["token"]
    api.credentials(HTTP_AUTHORIZATION=f"Token {token}")
    assert api.get("/api/auth/yo/").data["rol"] == "GERENTE"
    api.post("/api/auth/logout/")
    assert api.get("/api/auth/yo/").status_code == 401
