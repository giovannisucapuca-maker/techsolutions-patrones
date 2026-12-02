"""API de precios (GRASP Controlador: solo delega en ServicioPrecios)."""
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.catalogo.models import Producto

from .estrategias import REGISTRO
from .models import ConfiguracionPrecios
from .servicios import ServicioPrecios


def _config_json(c: ConfiguracionPrecios) -> dict:
    return {"estrategia": c.estrategia, "nombre": REGISTRO[c.estrategia].nombre,
            "porcentaje_descuento": str(c.porcentaje_descuento),
            "recargo_demanda": str(c.recargo_demanda), "recargo_temporada": str(c.recargo_temporada),
            "meses_temporada_alta": c.meses_temporada_alta,
            "disponibles": [{"codigo": k, "nombre": v.nombre} for k, v in REGISTRO.items()],
            "actualizado": c.actualizado}


@api_view(["GET", "PUT"])
def configuracion(request):
    """GET: cualquiera ve la estrategia vigente · PUT: solo administrador (RF10).
    PUT {"estrategia": "DESCUENTO", "porcentaje_descuento": 15}"""
    if request.method == "GET":
        return Response(_config_json(ConfiguracionPrecios.actual()))

    if not request.user.es_administrador():
        return Response({"detail": "Solo el administrador puede cambiar la estrategia de precios"},
                        status=403)
    campos = ("porcentaje_descuento", "recargo_demanda", "recargo_temporada", "meses_temporada_alta")
    try:
        config = ServicioPrecios.cambiar_estrategia(
            str(request.data.get("estrategia", "")).upper(), request.user,
            **{c: request.data.get(c) for c in campos})
    except (ValueError, ArithmeticError) as e:
        return Response({"detail": str(e)}, status=400)
    return Response(_config_json(config))


@api_view(["GET"])
def simular(request, pk):
    """Compara el precio de un producto con las tres estrategias."""
    producto = get_object_or_404(Producto, pk=pk)
    return Response({"producto": producto.nombre, "precio_base": str(producto.precio_base),
                     "vigente": ConfiguracionPrecios.actual().estrategia,
                     "estrategias": ServicioPrecios.simular(producto)})
