"""Carga usuarios por rol y productos de demostración.
Uso: python manage.py cargar_demo   (clave de todos: demo12345)
"""
from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.catalogo.models import Categoria, Producto
from apps.usuarios.models import Rol, Usuario
from apps.pagos.servicios import ServicioPagos

CLAVE_DEMO = "demo12345"

USUARIOS = [
    ("gerente", "Gabriel", "Gerente", Rol.GERENTE),
    ("contador", "Carla", "Contadora", Rol.CONTADOR),
    ("compras", "Carlos", "Compras", Rol.COMPRAS),
    ("vendedor", "Valeria", "Ventas", Rol.VENDEDOR),
    ("cliente", "Luis", "Cliente", Rol.CLIENTE),
]

PRODUCTOS = [
    ("P001", "Laptop Lenovo IdeaPad 3", "Cómputo", "2499.00", 12, 5),
    ("P002", "Mouse inalámbrico Logitech", "Accesorios", "59.90", 40, 10),
    ("P003", "Teclado mecánico Redragon", "Accesorios", "189.00", 4, 5),
    ("P004", "Monitor LG 24 pulgadas", "Cómputo", "649.00", 8, 3),
    ("P005", "Impresora Epson L3250", "Impresión", "799.00", 2, 3),
    ("P006", "Disco SSD Kingston 1TB", "Almacenamiento", "289.00", 25, 8),
    ("P007", "Memoria USB 64GB", "Almacenamiento", "35.00", 60, 15),
    ("P008", "Router TP-Link Archer", "Redes", "219.00", 9, 4),
]


class Command(BaseCommand):
    help = "Crea usuarios por rol y productos de demostración"

    def handle(self, *args, **opciones):
        for username, nombre, apellido, rol in USUARIOS:
            usuario, creado = Usuario.objects.get_or_create(
                username=username,
                defaults={"first_name": nombre, "last_name": apellido, "rol": rol},
            )
            if creado:
                usuario.set_password(CLAVE_DEMO)
                usuario.save()

        for codigo, nombre, categoria, precio, stock, minimo in PRODUCTOS:
            cat, _ = Categoria.objects.get_or_create(nombre=categoria)
            Producto.objects.get_or_create(
                codigo=codigo,
                defaults={"nombre": nombre, "categoria": cat, "precio_base": Decimal(precio),
                          "stock": stock, "stock_minimo": minimo},
            )
            ServicioPagos.sincronizar_configuracion()

        self.stdout.write(self.style.SUCCESS("Datos demo cargados. Clave de usuarios: demo12345"))