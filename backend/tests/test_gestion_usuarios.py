"""Gestión de usuarios por el Administrador."""
import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.usuarios.models import Rol, Usuario


@pytest.fixture
def admin(db):
    return Usuario.objects.create_user("admin", password="clave12345", rol=Rol.ADMINISTRADOR, first_name="Ana")


@pytest.fixture
def api(admin):
    c = APIClient()
    c.force_authenticate(admin)
    return c


NUEVO = {"username": "Valeria.R", "first_name": "Valeria", "last_name": "Rojas", "email": "valeria@techsolutions.pe",
         "dni": "45678912", "rol": "VENDEDOR", "password": "ClaveSegura2026"}


def test_solo_el_administrador_gestiona_usuarios(db):
    for rol in (Rol.GERENTE, Rol.VENDEDOR, Rol.CLIENTE):
        u = Usuario.objects.create_user(f"u_{rol}", password="clave12345", rol=rol)
        c = APIClient()
        c.force_authenticate(u)
        assert c.get("/api/usuarios/").status_code == 403
        assert c.post("/api/usuarios/", NUEVO, format="json").status_code == 403


def test_listar_con_filtros_y_conteo_por_rol(api):
    Usuario.objects.create_user("v1", rol=Rol.VENDEDOR, first_name="Vero")
    Usuario.objects.create_user("c1", rol=Rol.CLIENTE, first_name="Carlos", dni="70000005")
    datos = api.get("/api/usuarios/?rol=VENDEDOR").data
    assert [u["username"] for u in datos["usuarios"]] == ["v1"]
    assert {r["codigo"]: r["activos"] for r in datos["roles"]}["CLIENTE"] == 1
    assert [u["username"] for u in api.get("/api/usuarios/?q=7000").data["usuarios"]] == ["c1"]


def test_crear_usuario_y_que_pueda_iniciar_sesion(api):
    r = api.post("/api/usuarios/", NUEVO, format="json")
    assert r.status_code == 201 and r.data["username"] == "valeria.r" and r.data["rol"] == "VENDEDOR"
    login = APIClient().post("/api/auth/login/", {"username": "valeria.r", "password": "ClaveSegura2026"}, format="json")
    assert login.status_code == 200 and login.data["usuario"]["permisos"]["gestiona_pedidos"]


@pytest.mark.parametrize("cambio, mensaje", [
    ({"username": "admin"}, "ya existe"),
    ({"username": "mal usuario!"}, "inválido"),
    ({"password": "corta"}, "8"),
    ({"rol": "JEFE"}, "Rol"),
    ({"dni": "123"}, "8 dígitos"),
    ({"email": "no-es-correo"}, "correo"),
    ({"first_name": " "}, "nombre"),
])
def test_crear_valida_los_datos(api, cambio, mensaje):
    r = api.post("/api/usuarios/", {**NUEVO, **cambio}, format="json")
    assert r.status_code == 400 and mensaje in r.data["detail"]


def test_editar_datos_y_rol(api):
    u = Usuario.objects.create_user("v1", password="clave12345", rol=Rol.VENDEDOR, first_name="Vero")
    r = api.patch(f"/api/usuarios/{u.id}/", {"rol": "GERENTE", "last_name": "Paz"}, format="json")
    u.refresh_from_db()
    assert r.status_code == 200 and u.rol == Rol.GERENTE and u.last_name == "Paz"


def test_dar_rol_admin_da_acceso_al_panel_django(api):
    u = Usuario.objects.create_user("v1", rol=Rol.VENDEDOR, first_name="Vero")
    api.patch(f"/api/usuarios/{u.id}/", {"rol": "ADMIN"}, format="json")
    u.refresh_from_db()
    assert u.is_staff and u.is_superuser


def test_no_puede_quitarse_su_propio_rol_admin_ni_desactivarse(api, admin):
    assert api.patch(f"/api/usuarios/{admin.id}/", {"rol": "VENDEDOR"}, format="json").status_code == 400
    assert api.post(f"/api/usuarios/{admin.id}/estado/", {"activo": False}, format="json").status_code == 400


def test_siempre_queda_un_admin_activo(api, admin):
    otro = Usuario.objects.create_user("admin2", rol=Rol.ADMINISTRADOR, first_name="Otro")
    assert api.post(f"/api/usuarios/{otro.id}/estado/", {"activo": False}, format="json").status_code == 200
    admin.is_active = False            # simulamos que el primero ya no está activo
    admin.save()
    otro.is_active = True
    otro.save()
    assert api.patch(f"/api/usuarios/{otro.id}/", {"rol": "VENDEDOR"}, format="json").status_code == 400


def test_desactivar_cierra_sesiones_e_impide_el_ingreso(api):
    u = Usuario.objects.create_user("v1", password="clave12345", rol=Rol.VENDEDOR, first_name="Vero")
    Token.objects.create(user=u)
    r = api.post(f"/api/usuarios/{u.id}/estado/", {"activo": False}, format="json")
    assert r.status_code == 200 and r.data["activo"] is False and not Token.objects.filter(user=u).exists()
    login = APIClient().post("/api/auth/login/", {"username": "v1", "password": "clave12345"}, format="json")
    assert login.status_code == 403 and "desactivada" in login.data["detail"]
    api.post(f"/api/usuarios/{u.id}/estado/", {"activo": True}, format="json")
    assert APIClient().post("/api/auth/login/", {"username": "v1", "password": "clave12345"},
                            format="json").status_code == 200


def test_restablecer_clave_da_acceso_a_cliente_registrado_en_tienda(api):
    cliente = Usuario(username="70000002", rol=Rol.CLIENTE, first_name="María", dni="70000002")
    cliente.set_unusable_password()
    cliente.save()
    assert api.post(f"/api/usuarios/{cliente.id}/clave/", {"nueva": "corta"}, format="json").status_code == 400
    r = api.post(f"/api/usuarios/{cliente.id}/clave/", {"nueva": "Bienvenida2026"}, format="json")
    assert r.status_code == 200 and r.data["puede_iniciar_sesion"] is True
    assert APIClient().post("/api/auth/login/", {"username": "70000002", "password": "Bienvenida2026"},
                            format="json").status_code == 200


def test_usuario_inexistente(api):
    assert api.patch("/api/usuarios/9999/", {"rol": "VENDEDOR"}, format="json").status_code == 404
