from django.contrib.auth.models import AbstractUser
from django.db import models


class Rol(models.TextChoices):
    """Roles del caso TechSolutions (actores ACT01–ACT06)."""
    ADMINISTRADOR = "ADMIN", "Administrador del sistema"
    GERENTE = "GERENTE", "Gerente"
    CONTADOR = "CONTADOR", "Contador"
    COMPRAS = "COMPRAS", "Personal de Compras"
    VENDEDOR = "VENDEDOR", "Vendedor"
    CLIENTE = "CLIENTE", "Cliente"


class Usuario(AbstractUser):
    """Usuario de la plataforma con un rol de negocio.

    GRASP – Experto en información: el usuario conoce su rol,
    por eso él mismo responde qué permisos de negocio tiene.
    """
    rol = models.CharField(max_length=10, choices=Rol.choices, default=Rol.CLIENTE)

    ROLES_REPORTES = {Rol.GERENTE, Rol.CONTADOR}        # RF4
    ROLES_ALERTAS_STOCK = {Rol.GERENTE, Rol.COMPRAS}    # RF5

    def puede_ver_reportes_completos(self) -> bool:
        return self.rol in self.ROLES_REPORTES

    def recibe_alertas_stock(self) -> bool:
        return self.rol in self.ROLES_ALERTAS_STOCK

    def es_administrador(self) -> bool:
        return self.rol == Rol.ADMINISTRADOR

    def __str__(self):
        return f"{self.username} ({self.get_rol_display()})"