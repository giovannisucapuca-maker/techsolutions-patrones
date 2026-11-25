"""API de pedidos.

GRASP Controlador: las vistas traducen HTTP a comandos y se los pasan
al invocador. No contienen reglas de negocio: esas viven en los
estados (State) y en los comandos (Command).
"""
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.catalogo.models import Producto
from apps.usuarios.models import Rol

from .comandos import CrearPedidoComando, PagarPedidoComando, crear_comando
from .invocador import ERRORES_DE_NEGOCIO, InvocadorPedidos, NadaQueDeshacer
from .models import Pedido, RegistroComando

invocador = InvocadorPedidos()
GESTORES = {Rol.ADMINISTRADOR, Rol.VENDEDOR, Rol.GERENTE}


def _pedido_json(p: Pedido) -> dict:
    return {
        "id": p.id, "codigo": p.codigo, "estado": p.estado,
        "cliente": str(p.cliente) if p.cliente else None,
        "items": [{"producto_id": i.producto_id, "producto": i.producto.nombre, "cantidad": i.cantidad,
                   "precio_unitario": str(i.precio_unitario), "subtotal": str(i.subtotal)}
                  for i in p.items.select_related("producto")],
        "subtotal": str(p.subtotal()), "descuento_porcentaje": str(p.descuento_porcentaje),
        "monto_descuento": str(p.monto_descuento()), "total": str(p.total()),
        "acciones_permitidas": list(p.estado_actual.acciones),    # State -> botones de la interfaz
        "puede_deshacer": p.estado != "PAGADO" and p.historial.filter(deshecho=False).exclude(memento=None)
                                                            .exclude(comando="RESTAURAR").exists(),
        "pago": {"pasarela": p.pasarela_pago, "referencia": p.referencia_pago, "monto": str(p.monto_pagado),
                 "comprobante": p.comprobante, "fecha": p.pagado_en} if p.pagado_en else None,
        "creado": p.creado,
    }


def _pedidos_visibles(usuario):
    qs = Pedido.objects.prefetch_related("items")
    return qs if usuario.rol in GESTORES else qs.filter(cliente=usuario)


def _solo_gestores(request):
    if request.user.rol not in GESTORES:
        return Response({"detail": "Solo Administrador, Gerente o Vendedor"}, status=403)
    return None


@api_view(["GET", "POST"])
def pedidos(request):
    """GET lista · POST crea: {"items": [{"producto_id": 1, "cantidad": 2}]}"""
    if request.method == "GET":
        estado = request.query_params.get("estado")
        qs = _pedidos_visibles(request.user)
        if estado:
            qs = qs.filter(estado=estado.upper())
        return Response([_pedido_json(p) for p in qs[:100]])

    try:
        items = [(Producto.objects.get(pk=i["producto_id"], activo=True), int(i["cantidad"]))
                 for i in request.data.get("items", [])]
    except (Producto.DoesNotExist, KeyError, TypeError, ValueError):
        return Response({"detail": "Ítems inválidos"}, status=400)
    try:
        pedido = invocador.ejecutar(CrearPedidoComando(items, usuario=request.user))
    except ERRORES_DE_NEGOCIO as e:
        return Response({"detail": str(e)}, status=400)
    return Response(_pedido_json(pedido), status=201)


@api_view(["GET"])
def detalle(request, pk):
    return Response(_pedido_json(get_object_or_404(_pedidos_visibles(request.user), pk=pk)))


@api_view(["POST"])
def accion(request, pk, nombre_accion):
    """POST /api/pedidos/<id>/procesar/ · /aplicar_descuento/ {"porcentaje": 10} · /cancelar/"""
    if (denegado := _solo_gestores(request)):
        return denegado
    pedido = get_object_or_404(Pedido, pk=pk)
    try:
        pedido = invocador.ejecutar(crear_comando(nombre_accion, pedido, request.data, request.user))
    except ERRORES_DE_NEGOCIO as e:
        return Response({"detail": str(e)}, status=400)
    return Response(_pedido_json(pedido))


@api_view(["POST"])
def pagar(request, pk):
    """POST /api/pedidos/<id>/pagar/  {"pasarela": "YAPE", "celular": "987654321"}
    El cliente paga sus propios pedidos; los gestores pueden cobrar cualquiera.
    El MONTO no se recibe: lo calcula el servidor a partir del pedido."""
    pedido = get_object_or_404(_pedidos_visibles(request.user), pk=pk)
    comando = PagarPedidoComando(
        pedido, str(request.data.get("pasarela", "")),
        {"celular": str(request.data.get("celular", "")), "email": str(request.data.get("email", ""))},
        request.user)
    try:
        pedido = invocador.ejecutar(comando)
    except ERRORES_DE_NEGOCIO as e:
        return Response({"detail": str(e)}, status=400)
    if not comando.resultado.aprobado:
        return Response({"detail": comando.resultado.mensaje, "pedido": _pedido_json(pedido)}, status=402)
    return Response(_pedido_json(pedido))


@api_view(["GET"])
def historial(request, pk):
    pedido = get_object_or_404(_pedidos_visibles(request.user), pk=pk)
    return Response([{"id": r.id, "comando": r.comando, "descripcion": r.descripcion,
                      "estado_antes": r.estado_antes, "estado_despues": r.estado_despues,
                      "restaurable": r.memento is not None and r.comando != "RESTAURAR",
                      "deshecho": r.deshecho, "usuario": str(r.usuario), "fecha": r.fecha}
                     for r in pedido.historial.all()])


@api_view(["POST"])
def deshacer(request, pk):
    if (denegado := _solo_gestores(request)):
        return denegado
    pedido = get_object_or_404(Pedido, pk=pk)
    try:
        pedido = invocador.deshacer_ultimo(pedido, request.user)
    except (NadaQueDeshacer, *ERRORES_DE_NEGOCIO) as e:
        return Response({"detail": str(e)}, status=400)
    return Response(_pedido_json(pedido))


@api_view(["POST"])
def restaurar(request, pk):
    """RF8: POST /api/pedidos/<id>/restaurar/  {"registro_id": 5}"""
    if (denegado := _solo_gestores(request)):
        return denegado
    pedido = get_object_or_404(Pedido, pk=pk)
    try:
        registro_id = int(request.data.get("registro_id"))
    except (TypeError, ValueError):
        return Response({"detail": "registro_id inválido"}, status=400)
    try:
        pedido = invocador.restaurar(pedido, registro_id, request.user)
    except RegistroComando.DoesNotExist:
        return Response({"detail": "Registro no encontrado"}, status=404)
    except (NadaQueDeshacer, *ERRORES_DE_NEGOCIO) as e:
        return Response({"detail": str(e)}, status=400)
    return Response(_pedido_json(pedido))


@api_view(["POST"])
def lote(request):
    """Cola de comandos: {"acciones": [{"pedido_id": 1, "accion": "procesar"}, ...]}"""
    if (denegado := _solo_gestores(request)):
        return denegado
    for datos in request.data.get("acciones", []):
        pedido = Pedido.objects.filter(pk=datos.get("pedido_id")).first()
        if pedido is None:
            return Response({"detail": f"Pedido {datos.get('pedido_id')} no existe"}, status=400)
        try:
            invocador.encolar(crear_comando(datos.get("accion", ""), pedido, datos, request.user))
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
    return Response([r.__dict__ for r in invocador.ejecutar_cola()])