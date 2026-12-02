"""Autenticación por token para el frontend React.

GRASP Controlador: recibe el evento "iniciar sesión" y delega en el
sistema de autenticación de Django. Los permisos de negocio los
responde el propio Usuario (Experto en información).
"""
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Sum
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Usuario


def usuario_json(u) -> dict:
    return {
        "id": u.id, "username": u.username, "nombre": u.get_full_name() or u.username,
        "first_name": u.first_name, "last_name": u.last_name, "email": u.email, "dni": u.dni,
        "fecha_registro": u.date_joined, "ultimo_acceso": u.last_login,
        "rol": u.rol, "rol_nombre": u.get_rol_display(),
        "permisos": {
            "ver_reportes": u.puede_ver_reportes_completos(),
            "recibe_alertas": u.recibe_alertas_stock(),
            "es_admin": u.es_administrador(),
            "gestiona_pedidos": u.puede_vender(),
            "gestiona_inventario": u.rol in {"ADMIN", "COMPRAS"},
        },
    }


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    """POST /api/auth/login/  {"username": "gerente", "password": "demo12345"}"""
    usuario = authenticate(username=request.data.get("username", ""),
                           password=request.data.get("password", ""))
    if usuario is None:
        inactivo = Usuario.objects.filter(username=request.data.get("username", ""), is_active=False).first()
        if inactivo and inactivo.check_password(request.data.get("password", "")):
            return Response({"detail": "Tu cuenta está desactivada. Contacta al administrador."}, status=403)
        return Response({"detail": "Usuario o contraseña incorrectos"}, status=400)
    token, _ = Token.objects.get_or_create(user=usuario)
    usuario.last_login = timezone.now()
    usuario.save(update_fields=["last_login"])
    return Response({"token": token.key, "usuario": usuario_json(usuario)})


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response({"detail": "Sesión cerrada"})


@api_view(["GET"])
def yo(request):
    return Response(usuario_json(request.user))


@api_view(["GET", "PATCH"])
def perfil(request):
    """GET: datos del usuario y resumen de sus compras · PATCH: editar nombre, apellido y correo."""
    u = request.user
    if request.method == "PATCH":
        nombre = str(request.data.get("first_name", u.first_name)).strip()
        apellido = str(request.data.get("last_name", u.last_name)).strip()
        correo = str(request.data.get("email", u.email)).strip()
        if not nombre:
            return Response({"detail": "El nombre es obligatorio"}, status=400)
        if correo:
            try:
                validate_email(correo)
            except ValidationError:
                return Response({"detail": "El correo no es válido"}, status=400)
        u.first_name, u.last_name, u.email = nombre[:150], apellido[:150], correo
        u.save(update_fields=["first_name", "last_name", "email"])

    pedidos = u.pedidos.all()
    resumen = {
        "pedidos": pedidos.count(),
        "pagados": pedidos.filter(estado="PAGADO").count(),
        "pendientes_de_pago": pedidos.filter(estado__in=["CREADO", "PROCESADO"]).count(),
        "total_comprado": f'{pedidos.filter(estado="PAGADO").aggregate(t=Sum("monto_pagado"))["t"] or 0:.2f}',
    }
    return Response({**usuario_json(u), "compras": resumen})


@api_view(["POST"])
def cambiar_clave(request):
    """POST {"actual": "...", "nueva": "...", "confirmacion": "..."}
    Si es correcto, invalida el token anterior y devuelve uno nuevo."""
    u = request.user
    actual, nueva = request.data.get("actual", ""), request.data.get("nueva", "")
    if not u.check_password(actual):
        return Response({"detail": "La contraseña actual no es correcta"}, status=400)
    if nueva != request.data.get("confirmacion", ""):
        return Response({"detail": "La confirmación no coincide con la nueva contraseña"}, status=400)
    if nueva == actual:
        return Response({"detail": "La nueva contraseña debe ser distinta de la actual"}, status=400)
    try:
        validate_password(nueva, u)
    except ValidationError as e:
        return Response({"detail": " ".join(e.messages)}, status=400)
    u.set_password(nueva)
    u.save()
    Token.objects.filter(user=u).delete()
    return Response({"detail": "Contraseña actualizada", "token": Token.objects.create(user=u).key})
