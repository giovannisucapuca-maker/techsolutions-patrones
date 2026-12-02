"""API de clientes para el personal de ventas.

Al registrar una venta el vendedor busca al cliente por DNI:
1. Si ya está registrado, se selecciona.
2. Si no, se consulta el DNI (Adapter + Proxy, ver consulta_dni.py) y con
   esos datos se registra al cliente en un clic.

GRASP Controlador: traduce HTTP a llamadas al servicio de DNI y al modelo.
"""
from django.db.models import Q
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .consulta_dni import ErrorConsultaDNI, dni_valido, servicio_dni
from .models import Rol, Usuario


def cliente_json(u: Usuario) -> dict:
    return {"id": u.id, "dni": u.dni, "nombre": u.nombre_visible(), "email": u.email, "username": u.username}


def _solo_ventas(request):
    if not request.user.puede_vender():
        return Response({"detail": "Solo el personal de ventas puede gestionar clientes"}, status=403)
    return None


@api_view(["GET", "POST"])
def clientes(request):
    """GET ?q=texto  -> busca clientes por DNI o nombre.
    POST {"dni": "70000002", "email": "..."} -> registra al cliente con los datos del DNI."""
    if (denegado := _solo_ventas(request)):
        return denegado
    if request.method == "GET":
        q = request.query_params.get("q", "").strip()
        qs = Usuario.objects.filter(rol=Rol.CLIENTE, is_active=True)
        if q:
            qs = qs.filter(Q(dni__startswith=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
                           | Q(username__icontains=q))
        return Response([cliente_json(u) for u in qs.order_by("first_name", "last_name")[:20]])

    dni = str(request.data.get("dni", "")).strip()
    if not dni_valido(dni):
        return Response({"detail": "El DNI debe tener 8 dígitos"}, status=400)
    if Usuario.objects.filter(dni=dni).exists():
        return Response({"detail": "Ya existe un usuario con ese DNI"}, status=400)
    try:
        persona = servicio_dni().consultar(dni)          # los nombres salen del servicio, no del navegador
    except ErrorConsultaDNI as e:
        return Response({"detail": str(e)}, status=503)
    if persona is None:
        return Response({"detail": "DNI no encontrado"}, status=404)
    username = dni if not Usuario.objects.filter(username=dni).exists() else f"cliente{dni}"
    cliente = Usuario(username=username, dni=dni, rol=Rol.CLIENTE, first_name=persona.nombres[:150],
                      last_name=persona.apellidos[:150], email=str(request.data.get("email", "")).strip()[:254])
    cliente.set_unusable_password()       # podrá activar su acceso después; por ahora solo compra en tienda
    cliente.save()
    return Response(cliente_json(cliente), status=201)


@api_view(["GET"])
def buscar_por_dni(request, dni):
    """GET /api/clientes/dni/70000002/
    -> {"registrado": true, "cliente": {...}}  si ya es cliente
    -> {"registrado": false, "persona": {...}, "fuente": "..."}  si se encontró en el servicio de DNI"""
    if (denegado := _solo_ventas(request)):
        return denegado
    if not dni_valido(dni):
        return Response({"detail": "El DNI debe tener 8 dígitos"}, status=400)
    existente = Usuario.objects.filter(dni=dni).first()
    if existente:
        if existente.rol != Rol.CLIENTE:
            return Response({"detail": "Ese DNI pertenece a un empleado, no a un cliente"}, status=400)
        return Response({"registrado": True, "cliente": cliente_json(existente)})
    servicio = servicio_dni()
    try:
        persona = servicio.consultar(dni)
    except ErrorConsultaDNI as e:
        return Response({"detail": str(e)}, status=503)
    if persona is None:
        return Response({"detail": "DNI no encontrado"}, status=404)
    return Response({"registrado": False, "persona": persona.como_dict(), "fuente": servicio.fuente})
