"""Carga usuarios por rol (incluido admin), productos, pasarelas y pedidos de demostración.
Uso: python manage.py cargar_demo   (clave de todos: demo12345)
Los pedidos de ejemplo se crean solo si la base todavía no tiene pedidos, y se
generan con los mismos comandos de la aplicación (Command, State, Adapter, Observer).
"""
from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.catalogo.models import Categoria, Producto
from apps.pagos.servicios import ServicioPagos
from apps.usuarios.models import Rol, Usuario

CLAVE_DEMO = "demo12345"
DNI_CLIENTE_DEMO = "70000001"     # coincide con la persona simulada del servicio de DNI

USUARIOS = [
    ("admin", "Ana", "Administradora", Rol.ADMINISTRADOR),
    ("gerente", "Gabriel", "Gerente", Rol.GERENTE),
    ("contador", "Carla", "Contadora", Rol.CONTADOR),
    ("compras", "Carlos", "Compras", Rol.COMPRAS),
    ("vendedor", "Valeria", "Ventas", Rol.VENDEDOR),
    ("cliente", "Luis Alberto", "Ramírez Quispe", Rol.CLIENTE),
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

        cliente = Usuario.objects.get(username="cliente")
        if not cliente.dni and not Usuario.objects.filter(dni=DNI_CLIENTE_DEMO).exists():
            cliente.dni = DNI_CLIENTE_DEMO
            cliente.save(update_fields=["dni"])

        ServicioPagos.sincronizar_configuracion()
        creados = self._pedidos_de_ejemplo()
        corregidos = self._corregir_clientes_de_pedidos(cliente)
        self.stdout.write(self.style.SUCCESS(
            f"Datos demo cargados ({creados} pedidos de ejemplo, {corregidos} pedidos corregidos). "
            "Clave de usuarios: demo12345"))

    @staticmethod
    def _corregir_clientes_de_pedidos(cliente_demo) -> int:
        """Pedidos antiguos registrados por el personal quedaron con el empleado como 'cliente'.
        Se corrigen: el empleado pasa a ser el responsable y el cliente demo, el comprador."""
        from apps.pedidos.models import Pedido
        corregidos = 0
        for p in Pedido.objects.select_related("cliente").exclude(cliente__rol=Rol.CLIENTE):
            p.creado_por_id = p.creado_por_id or p.cliente_id
            p.cliente = cliente_demo
            p.save(update_fields=["cliente", "creado_por"])
            corregidos += 1
        return corregidos

    def _pedidos_de_ejemplo(self) -> int:
        from apps.pedidos.comandos import (AplicarDescuentoComando, CancelarPedidoComando,
                                           CrearPedidoComando, PagarPedidoComando, ProcesarPedidoComando)
        from apps.pedidos.invocador import InvocadorPedidos
        from apps.pedidos.models import Pedido

        if Pedido.objects.exists():
            return 0
        inv = InvocadorPedidos()
        vendedor = Usuario.objects.get(username="vendedor")
        cliente = Usuario.objects.get(username="cliente")
        p = {c: Producto.objects.get(codigo=c) for c in ("P002", "P006", "P007", "P009", "P013", "P017", "P014")}

        # (cliente, ítems, descuento, pasarela de pago, estado final)
        ejemplos = [
            (cliente, [(p["P002"], 2), (p["P017"], 1)], None, ("YAPE", {"celular": "987654321"}), "PAGADO"),
            (cliente, [(p["P013"], 1)], 10, ("PAYPAL", {"email": "luis@correo.com"}), "PAGADO"),
            (vendedor, [(p["P009"], 2)], None, ("PLIN", {"celular": "912345678"}), "PAGADO"),
            (vendedor, [(p["P006"], 3)], 5, None, "PROCESADO"),
            (cliente, [(p["P007"], 4)], None, None, "CREADO"),
            (vendedor, [(p["P014"], 1)], None, None, "CANCELADO"),
        ]
        # Si los registró el vendedor, el cliente es Luis y el vendedor queda como responsable de venta
        for dueno, items, descuento, pago, final in ejemplos:
            pedido = inv.ejecutar(CrearPedidoComando(items, cliente=cliente, usuario=dueno))
            if descuento:
                inv.ejecutar(AplicarDescuentoComando(pedido, descuento, vendedor))
            if final in ("PROCESADO", "PAGADO"):
                inv.ejecutar(ProcesarPedidoComando(pedido, vendedor))
            if pago:
                inv.ejecutar(PagarPedidoComando(pedido, pago[0], pago[1], dueno))
            if final == "CANCELADO":
                inv.ejecutar(CancelarPedidoComando(pedido, vendedor))
        return len(ejemplos)
