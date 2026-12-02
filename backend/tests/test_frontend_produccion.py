"""En producción Django entrega la aplicación React compilada junto con la API."""
import pytest
from django.test import Client


@pytest.fixture
def dist(tmp_path, settings):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<div id='root'></div>", encoding="utf-8")
    (tmp_path / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    settings.FRONTEND_DIST = tmp_path
    return tmp_path


def test_rutas_de_react_devuelven_index(dist):
    for ruta in ("/", "/catalogo", "/pedidos/5"):
        r = Client().get(ruta)
        assert r.status_code == 200 and b"root" in b"".join(r.streaming_content)


def test_archivos_del_build_se_entregan_tal_cual(dist):
    r = Client().get("/assets/app.js")
    assert r.status_code == 200 and b"console.log" in b"".join(r.streaming_content)


def test_no_se_puede_salir_de_la_carpeta_del_build(dist):
    r = Client().get("/../../config/settings.py")
    assert b"SECRET_KEY" not in b"".join(r.streaming_content)


def test_la_api_no_la_atrapa_el_frontend(dist, db):
    assert Client().get("/api/auth/yo/").status_code == 401


def test_sin_build_avisa_como_compilar(settings, tmp_path):
    settings.FRONTEND_DIST = tmp_path / "no_existe"
    assert Client().get("/catalogo").status_code == 404
