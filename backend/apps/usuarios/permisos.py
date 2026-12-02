from rest_framework.permissions import BasePermission

from .models import Rol


class EsAdministrador(BasePermission):
    """Solo el rol Administrador del sistema."""
    message = "Solo el administrador puede realizar esta acción."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.es_administrador())


class PuedeGestionarInventario(BasePermission):
    """Administrador y Compras: configurar mínimos y registrar entradas."""
    message = "Solo Administrador o Compras pueden realizar esta acción."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and request.user.rol in {Rol.ADMINISTRADOR, Rol.COMPRAS})
