"""Autenticación por token para el frontend React.

GRASP Controlador: recibe el evento "iniciar sesión" y delega en el
sistema de autenticación de Django. Los permisos de negocio los
responde el propio Usuario (Experto en información).
"""
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def usuario_json(u) -> dict:
    return {
        "id": u.id, "username": u.username, "nombre": u.get_full_name() or u.username,
        "rol": u.rol, "rol_nombre": u.get_rol_display(),
        "permisos": {
            "ver_reportes": u.puede_ver_reportes_completos(),
            "recibe_alertas": u.recibe_alertas_stock(),
            "es_admin": u.es_administrador(),
            "gestiona_pedidos": u.rol in {"ADMIN", "VENDEDOR", "GERENTE"},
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
        return Response({"detail": "Usuario o contraseña incorrectos"}, status=400)
    token, _ = Token.objects.get_or_create(user=usuario)
    return Response({"token": token.key, "usuario": usuario_json(usuario)})


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response({"detail": "Sesión cerrada"})


@api_view(["GET"])
def yo(request):
    return Response(usuario_json(request.user))