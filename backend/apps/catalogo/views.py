"""API del catálogo.

El cliente solo usa el iterador: pide una página y recibe productos
ordenados, filtrados y con el precio final calculado por la estrategia
vigente (integración Iterator + Strategy).
"""
from decimal import Decimal, InvalidOperation

from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.precios.servicios import ServicioPrecios

from .iteradores import ColeccionProductos, FiltroCatalogo
from .models import Categoria


def _decimal(valor):
    if valor in (None, ""):
        return None
    return Decimal(valor)


@api_view(["GET"])
def productos(request):
    """GET /api/catalogo/productos/?q=mouse&categoria=2&precio_min=10&precio_max=500
                                    &disponibles=1&orden=precio&pagina=1&tamano=6"""
    p = request.query_params
    try:
        filtro = FiltroCatalogo(
            texto=p.get("q", "").strip(),
            categoria_id=int(p["categoria"]) if p.get("categoria") else None,
            precio_min=_decimal(p.get("precio_min")),
            precio_max=_decimal(p.get("precio_max")),
            solo_disponibles=p.get("disponibles") == "1",
            orden=p.get("orden", "nombre"),
        )
        iterador = ColeccionProductos().crear_iterador(filtro, int(p.get("tamano", 6)))
        pagina = iterador.ir_a_pagina(int(p.get("pagina", 1)))
    except (ValueError, InvalidOperation) as e:
        return Response({"detail": f"Parámetros inválidos: {e}"}, status=400)

    calculadora = ServicioPrecios.calculadora()        # Strategy vigente
    return Response({
        "pagina": pagina.numero,
        "total_paginas": pagina.total_paginas,
        "total_productos": pagina.total_productos,
        "tiene_siguiente": pagina.tiene_siguiente,
        "tiene_anterior": pagina.tiene_anterior,
        "estrategia_precio": calculadora.estrategia.nombre,
        "productos": [{
            "id": prod.id, "codigo": prod.codigo, "nombre": prod.nombre,
            "categoria": prod.categoria.nombre, "precio_base": str(prod.precio_base),
            "precio_final": str(calculadora.precio(prod)), "stock": prod.stock,
            "disponible": prod.stock > 0,
        } for prod in pagina.productos],
    })


@api_view(["GET"])
def categorias(request):
    return Response([{"id": c.id, "nombre": c.nombre} for c in Categoria.objects.all()])
