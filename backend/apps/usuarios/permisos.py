from rest_framework.permissions import BasePermission


class EsAdministrador(BasePermission):
    """Solo el rol Administrador del sistema."""
    message = "Solo el administrador puede realizar esta acción."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.es_administrador())