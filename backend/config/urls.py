from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404
from django.urls import include, path, re_path


def frontend(request, ruta=""):
    """Entrega la aplicación React compilada (frontend/dist).
    Si la ruta es un archivo (favicon, assets) lo devuelve; si no, index.html
    para que React Router muestre la pantalla (/catalogo, /pedidos, ...)."""
    base = settings.FRONTEND_DIST.resolve()
    archivo = (base / ruta).resolve()
    if ruta and archivo.is_file() and archivo.is_relative_to(base):
        return FileResponse(open(archivo, "rb"))
    indice = base / "index.html"
    if not indice.is_file():
        raise Http404("Frontend no compilado: ejecuta 'npm run build' en la carpeta frontend")
    return FileResponse(open(indice, "rb"), content_type="text/html")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.usuarios.urls")),
    path("api/clientes/", include("apps.usuarios.urls_clientes")),
    path("api/usuarios/", include("apps.usuarios.urls_gestion")),
    path("api/pagos/", include("apps.pagos.urls")),
    path("api/reportes/", include("apps.reportes.urls")),
    path("api/inventario/", include("apps.inventario.urls")),
    path("api/pedidos/", include("apps.pedidos.urls")),
    path("api/precios/", include("apps.precios.urls")),
    path("api/catalogo/", include("apps.catalogo.urls")),
    # Todo lo que no sea /api/ ni /admin/ es la aplicación React
    re_path(r"^(?!api/|admin/|static/)(?P<ruta>.*)$", frontend, name="frontend"),
]
