from django.contrib.auth.models import AbstractUser
from django.db import models


class Rol(models.TextChoices):
    """Roles definidos en el caso TechSolutions (actores ACT01–ACT06)."""
    ADMINISTRADOR = "ADMIN", "Administrador del sistema"
    GERENTE = "GERENTE", "Gerente"
    CONTADOR = "CONTADOR", "Contador"
    COMPRAS = "COMPRAS", "Personal de Compras"
    VENDEDOR = "VENDEDOR", "Vendedor"
    CLIENTE = "CLIENTE", "Cliente"


class Usuario(AbstractUser):
    """Usuario de la plataforma con un rol de negocio.

    GRASP – Information Expert: el propio usuario sabe responder
    qué permisos de negocio tiene según su rol.
    """
    rol = models.CharField(max_length=10, choices=Rol.choices, default=Rol.CLIENTE)
    # DNI peruano (8 dígitos). Opcional para el personal, se usa para identificar al cliente en la boleta.
    dni = models.CharField("DNI", max_length=8, unique=True, null=True, blank=True)

    # Roles autorizados por regla de negocio (RF4 y RF5)
    ROLES_REPORTES = {Rol.GERENTE, Rol.CONTADOR}
    ROLES_ALERTAS_STOCK = {Rol.GERENTE, Rol.COMPRAS}
    ROLES_VENTAS = {Rol.ADMINISTRADOR, Rol.VENDEDOR, Rol.GERENTE}

    def puede_ver_reportes_completos(self) -> bool:
        return self.rol in self.ROLES_REPORTES

    def recibe_alertas_stock(self) -> bool:
        return self.rol in self.ROLES_ALERTAS_STOCK

    def puede_vender(self) -> bool:
        """Registra ventas a nombre de un cliente (y es su responsable de venta)."""
        return self.rol in self.ROLES_VENTAS

    def nombre_visible(self) -> str:
        return self.get_full_name() or self.username

    def es_administrador(self) -> bool:
        return self.rol == Rol.ADMINISTRADOR

    def __str__(self):
        return f"{self.username} ({self.get_rol_display()})"
