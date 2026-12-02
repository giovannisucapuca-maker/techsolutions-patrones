"""API de reportes.

La vista (GRASP Controlador) NUNCA usa el servicio real directamente:
siempre pasa por el proxy. Así no hay forma de saltarse la protección.
"""
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .exportadores import EXPORTADORES
from .models import AccesoReporte
from .servicios import AccesoDenegado, ProxyReportes

proxy = ProxyReportes()   # una sola instancia: mantiene la carga perezosa


@api_view(["GET"])
def obtener_reporte(request, tipo):
    """GET /api/reportes/ventas/?dias=30   (&refrescar=1 para ignorar la caché)"""
    try:
        dias = int(request.query_params.get("dias", 30))
    except ValueError:
        return Response({"detail": "El parámetro 'dias' debe ser un número"}, status=400)
    refrescar = request.query_params.get("refrescar") == "1"
    try:
        return Response(proxy.generar(tipo, dias, request.user, refrescar=refrescar))
    except AccesoDenegado as e:
        return Response({"detail": str(e)}, status=403)
    except ValueError as e:
        return Response({"detail": str(e)}, status=400)


@api_view(["GET"])
def exportar_reporte(request, tipo):
    """GET /api/reportes/ventas/exportar/?dias=30&formato=pdf|xlsx
    También pasa por el Proxy: mismos permisos, caché y auditoría que la consulta."""
    exportador = EXPORTADORES.get(request.query_params.get("formato", "pdf"))
    if exportador is None:
        return Response({"detail": "Formato no soportado. Use pdf o xlsx."}, status=400)
    try:
        dias = int(request.query_params.get("dias", 30))
        reporte = proxy.generar(tipo, dias, request.user)
    except AccesoDenegado as e:
        return Response({"detail": str(e)}, status=403)
    except ValueError as e:
        return Response({"detail": str(e)}, status=400)
    nombre = f"reporte_{tipo}_{timezone.localdate():%Y%m%d}.{exportador.extension}"
    respuesta = HttpResponse(exportador.exportar(tipo, reporte, request.user), content_type=exportador.tipo_contenido)
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return respuesta


@api_view(["GET"])
def historial_accesos(request):
    """Últimos accesos (solo Gerente/Contador)."""
    if not request.user.puede_ver_reportes_completos():
        return Response({"detail": "Acceso denegado"}, status=403)
    accesos = AccesoReporte.objects.select_related("usuario")[:30]
    return Response([{"usuario": str(a.usuario), "tipo": a.tipo, "permitido": a.permitido,
                      "desde_cache": a.desde_cache, "fecha": a.fecha} for a in accesos])
