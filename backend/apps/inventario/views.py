"""API de inventario y notificaciones (GRASP Controlador: solo delega)."""
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.catalogo.models import Producto
from apps.usuarios.models import Rol
from apps.usuarios.permisos import PuedeGestionarInventario

from .models import MovimientoInventario
from .servicios import ServicioInventario, StockInsuficiente

servicio = ServicioInventario()


def _producto_json(p):
    return {"id": p.id, "codigo": p.codigo, "nombre": p.nombre, "categoria": p.categoria.nombre,
            "stock": p.stock, "stock_minimo": p.stock_minimo, "bajo_minimo": p.esta_bajo_minimo()}


def _leer_cantidad(request, campo):
    try:
        return int(request.data.get(campo)), None
    except (TypeError, ValueError):
        return None, Response({"detail": f"'{campo}' debe ser un número entero"}, status=400)


@api_view(["GET"])
def listar_stock(request):
    """GET /api/inventario/productos/?bajo_minimo=1"""
    productos = [_producto_json(p) for p in Producto.objects.select_related("categoria").filter(activo=True)]
    if request.query_params.get("bajo_minimo") == "1":
        productos = [p for p in productos if p["bajo_minimo"]]
    return Response(productos)


@api_view(["PATCH"])
@permission_classes([PuedeGestionarInventario])
def configurar_minimo(request, pk):
    """RF6: PATCH /api/inventario/productos/<id>/minimo/  {"stock_minimo": 10}"""
    minimo, error = _leer_cantidad(request, "stock_minimo")
    if error:
        return error
    try:
        producto = servicio.configurar_minimo(get_object_or_404(Producto, pk=pk), minimo, request.user)
    except ValueError as e:
        return Response({"detail": str(e)}, status=400)
    return Response(_producto_json(producto))


@api_view(["POST"])
def registrar_movimiento(request, pk):
    """POST /api/inventario/productos/<id>/movimiento/  {"tipo": "SALIDA", "cantidad": 3}
    Entradas: Administrador o Compras.  Salidas: también Vendedor."""
    tipo = str(request.data.get("tipo", "")).upper()
    permitidos = {"ENTRADA": {Rol.ADMINISTRADOR, Rol.COMPRAS},
                  "SALIDA": {Rol.ADMINISTRADOR, Rol.COMPRAS, Rol.VENDEDOR}}
    if tipo not in permitidos:
        return Response({"detail": "tipo debe ser ENTRADA o SALIDA"}, status=400)
    if request.user.rol not in permitidos[tipo]:
        return Response({"detail": "No tiene permiso para este movimiento"}, status=403)
    cantidad, error = _leer_cantidad(request, "cantidad")
    if error:
        return error

    producto = get_object_or_404(Producto, pk=pk)
    try:
        if tipo == "ENTRADA":
            producto = servicio.registrar_entrada(producto, cantidad, request.user)
        else:
            producto = servicio.registrar_salida(producto, cantidad, request.user)
    except (StockInsuficiente, ValueError) as e:
        return Response({"detail": str(e)}, status=400)
    return Response(_producto_json(producto))


@api_view(["GET"])
def historial_movimientos(request, pk):
    movimientos = MovimientoInventario.objects.filter(producto_id=pk)[:50]
    return Response([{"tipo": m.tipo, "cantidad": m.cantidad, "stock_anterior": m.stock_anterior,
                      "stock_resultante": m.stock_resultante, "usuario": str(m.usuario),
                      "fecha": m.fecha} for m in movimientos])


@api_view(["GET"])
def mis_notificaciones(request):
    """GET /api/inventario/notificaciones/?no_leidas=1"""
    qs = request.user.notificaciones.select_related("producto")
    if request.query_params.get("no_leidas") == "1":
        qs = qs.filter(leida=False)
    return Response([{"id": n.id, "mensaje": n.mensaje, "producto": n.producto.codigo,
                      "leida": n.leida, "fecha": n.fecha} for n in qs[:50]])


@api_view(["POST"])
def marcar_leida(request, pk):
    notificacion = get_object_or_404(request.user.notificaciones, pk=pk)
    notificacion.leida = True
    notificacion.save(update_fields=["leida"])
    return Response({"id": notificacion.id, "leida": True})
