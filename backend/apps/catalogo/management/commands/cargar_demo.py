"""Carga usuarios por rol (incluido admin), productos y pasarelas de demostración.
Uso: python manage.py cargar_demo   (clave de todos: demo12345)
"""
from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.catalogo.models import Categoria, Producto
from apps.pagos.servicios import ServicioPagos
from apps.usuarios.models import Rol, Usuario

CLAVE_DEMO = "demo12345"

USUARIOS = [
    ("admin", "Ana", "Administradora", Rol.ADMINISTRADOR),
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
    ("P009", "Audífonos HyperX Cloud", "Accesorios", "259.00", 15, 5),
    ("P010", "Webcam Logitech C920", "Accesorios", "329.00", 6, 4),
    ("P011", "Laptop HP 15 Ryzen 5", "Cómputo", "2199.00", 7, 3),
    ("P012", "Tablet Samsung Galaxy A9", "Cómputo", "899.00", 0, 2),
    ("P013", "Disco externo Seagate 2TB", "Almacenamiento", "349.00", 18, 5),
    ("P014", "Switch TP-Link 8 puertos", "Redes", "99.00", 22, 6),
    ("P015", "Impresora HP Smart Tank 580", "Impresión", "899.00", 5, 2),
    ("P016", "Tóner HP 85A", "Impresión", "189.00", 30, 10),
    ("P017", "Mousepad gamer XL", "Accesorios", "45.00", 50, 10),
    ("P018", "Repetidor WiFi Xiaomi", "Redes", "79.00", 3, 4),
]


class Command(BaseCommand):
    help = "Crea usuarios por rol, productos y pasarelas de demostración"

    def handle(self, *args, **opciones):
        for username, nombre, apellido, rol in USUARIOS:
            usuario, creado = Usuario.objects.get_or_create(
                username=username,
                defaults={"first_name": nombre, "last_name": apellido, "rol": rol},
            )
            if creado:
                usuario.set_password(CLAVE_DEMO)
                if rol == Rol.ADMINISTRADOR:        # acceso también al panel /admin
                    usuario.is_staff = usuario.is_superuser = True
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