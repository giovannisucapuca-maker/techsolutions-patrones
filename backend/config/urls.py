from django.contrib import admin
from django.urls import include, path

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
]
