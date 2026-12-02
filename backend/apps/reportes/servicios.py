"""PATRÓN PROXY – Control de acceso a reportes financieros (RF3, RF4).

- Subject:      ServicioReportes (interfaz común).
- RealSubject:  ServicioReportesReal (calcula los reportes; es "costoso").
- Proxy:        ProxyReportes (sustituto que controla el acceso).

El cliente (la vista) usa el proxy exactamente igual que usaría el
servicio real: no sabe que hay una capa de protección delante.

El proxy es un "sustituto inteligente" (nivel sobresaliente):
1. Protección: valida autenticación y rol (solo Gerente o Contador).
2. Carga perezosa: el servicio real se crea recién cuando un usuario
   autorizado lo necesita por primera vez.
3. Caché: guarda el reporte generado durante un tiempo; las consultas
   repetidas no vuelven a calcularlo.
4. Auditoría: registra cada acceso permitido o denegado.
"""
from abc import ABC, abstractmethod
from datetime import timedelta
from decimal import Decimal

from django.core.cache import cache
from django.db.models import Count, F, Sum
from django.utils import timezone

from apps.catalogo.models import Producto
from apps.pagos.models import Transaccion

from .models import AccesoReporte

TIPOS_REPORTE = ("ventas", "inventario")


class AccesoDenegado(Exception):
    pass


class ServicioReportes(ABC):
    """Subject: lo que el cliente espera de cualquier servicio de reportes."""

    @abstractmethod
    def generar(self, tipo: str, dias: int, usuario) -> dict:
        ...


class ServicioReportesReal(ServicioReportes):
    """RealSubject: consulta la base de datos y arma el reporte."""

    def generar(self, tipo: str, dias: int, usuario=None) -> dict:
        if tipo == "ventas":
            return self._reporte_ventas(dias)
        if tipo == "inventario":
            return self._reporte_inventario()
        raise ValueError(f"Tipo de reporte desconocido: {tipo}")

    @staticmethod
    def _reporte_ventas(dias: int) -> dict:
        desde = timezone.now() - timedelta(days=dias)
        aprobadas = Transaccion.objects.filter(estado="APROBADO", fecha__gte=desde)
        movimientos = list(Transaccion.objects.filter(fecha__gte=desde).select_related("usuario")[:200])
        pedidos = ServicioReportesReal._pedidos_por_codigo(t.pedido_id for t in movimientos)
        por_pasarela = (aprobadas.values("pasarela")
                        .annotate(total=Sum("monto"), cantidad=Count("id"))
                        .order_by("pasarela"))
        return {
            "titulo": f"Ventas de los últimos {dias} días",
            "total_ventas": f'{aprobadas.aggregate(t=Sum("monto"))["t"] or Decimal("0"):.2f}',
            "cantidad_operaciones": aprobadas.count(),
            "rechazadas": Transaccion.objects.filter(fecha__gte=desde).exclude(estado="APROBADO").count(),
            "por_pasarela": [{"pasarela": f["pasarela"], "total": f'{f["total"]:.2f}',
                              "cantidad": f["cantidad"]} for f in por_pasarela],
            # Detalle de cada intento de pago del periodo (aprobados y rechazados)
            "pagos": [{"fecha": t.fecha.isoformat(), "pedido": t.pedido_id, "pasarela": t.pasarela,
                       "monto": f"{t.monto:.2f}", "estado": t.estado, "referencia": t.referencia or "",
                       "usuario": str(t.usuario) if t.usuario else "—", "mensaje": t.mensaje,
                       **ServicioReportesReal._cliente_y_responsable(pedidos.get(t.pedido_id))}
                      for t in movimientos],
            "por_responsable": ServicioReportesReal._ventas_por_responsable(desde),
            "generado": timezone.now().isoformat(),
        }

    # ---------- Cliente y responsable de venta ----------
    @staticmethod
    def _pedidos_por_codigo(codigos) -> dict:
        from apps.pedidos.models import Pedido
        ids = {int(c.split("-")[1]): c for c in codigos if c.startswith("PED-") and c.split("-")[1].isdigit()}
        return {ids[p.pk]: p for p in Pedido.objects.filter(pk__in=ids).select_related("cliente", "creado_por")}

    @staticmethod
    def _cliente_y_responsable(pedido) -> dict:
        if pedido is None:
            return {"cliente": "—", "cliente_dni": "", "responsable": "—"}
        vendio_personal = pedido.creado_por_id and pedido.creado_por_id != pedido.cliente_id
        return {"cliente": pedido.cliente.nombre_visible() if pedido.cliente else "—",
                "cliente_dni": (pedido.cliente.dni or "") if pedido.cliente else "",
                "responsable": pedido.creado_por.nombre_visible() if vendio_personal else "Compra en línea"}

    @staticmethod
    def _ventas_por_responsable(desde) -> list[dict]:
        """Cuánto vendió cada vendedor (pedidos PAGADOS del periodo)."""
        from apps.pedidos.models import Pedido
        resumen: dict[str, dict] = {}
        for p in Pedido.objects.filter(estado="PAGADO", pagado_en__gte=desde).select_related("creado_por"):
            vendio_personal = p.creado_por_id and p.creado_por_id != p.cliente_id
            nombre = p.creado_por.nombre_visible() if vendio_personal else "Compra en línea"
            fila = resumen.setdefault(nombre, {"responsable": nombre, "ventas": 0, "total": Decimal("0")})
            fila["ventas"] += 1
            fila["total"] += p.monto_pagado or Decimal("0")
        return [{**f, "total": f"{f['total']:.2f}"}
                for f in sorted(resumen.values(), key=lambda f: f["total"], reverse=True)]

    @staticmethod
    def _reporte_inventario() -> dict:
        productos = Producto.objects.filter(activo=True)
        valor = productos.aggregate(v=Sum(F("precio_base") * F("stock")))["v"] or Decimal("0.00")
        bajo_minimo = [p for p in productos if p.esta_bajo_minimo()]
        return {
            "titulo": "Inventario valorizado",
            "valor_total": f"{valor:.2f}",
            "total_productos": productos.count(),
            "productos_bajo_minimo": [{"codigo": p.codigo, "nombre": p.nombre, "stock": p.stock,
                                       "stock_minimo": p.stock_minimo} for p in bajo_minimo],
            "generado": timezone.now().isoformat(),
        }


class ProxyReportes(ServicioReportes):
    """Proxy: protección + carga perezosa + caché + auditoría."""
    TIEMPO_CACHE = 300  # segundos (5 minutos)

    def __init__(self):
        self._servicio_real: ServicioReportesReal | None = None   # aún no se crea (lazy)

    def _obtener_servicio_real(self) -> ServicioReportesReal:
        if self._servicio_real is None:
            self._servicio_real = ServicioReportesReal()
        return self._servicio_real

    @staticmethod
    def _clave_cache(tipo: str, dias: int) -> str:
        return f"reporte:{tipo}:{dias}"

    def generar(self, tipo: str, dias: int, usuario, refrescar: bool = False) -> dict:
        # 1. Protección (RF3 y RF4)
        if not (usuario and usuario.is_authenticated and usuario.puede_ver_reportes_completos()):
            AccesoReporte.objects.create(usuario=usuario if usuario and usuario.is_authenticated else None,
                                         tipo=tipo, permitido=False)
            raise AccesoDenegado("Solo Gerente o Contador pueden ver reportes financieros completos.")
        if tipo not in TIPOS_REPORTE:
            raise ValueError(f"Tipo de reporte desconocido: {tipo}")

        # 2. Caché
        clave = self._clave_cache(tipo, dias)
        reporte = None if refrescar else cache.get(clave)
        desde_cache = reporte is not None

        # 3. Carga perezosa del servicio real, solo si hace falta calcular
        if reporte is None:
            reporte = self._obtener_servicio_real().generar(tipo, dias)
            cache.set(clave, reporte, self.TIEMPO_CACHE)

        # 4. Auditoría
        AccesoReporte.objects.create(usuario=usuario, tipo=tipo, permitido=True, desde_cache=desde_cache)
        return {**reporte, "desde_cache": desde_cache}

    @classmethod
    def invalidar_cache(cls) -> None:
        """Se llama cuando cambian los datos (ej. nuevo pago)."""
        for tipo in TIPOS_REPORTE:
            for dias in (7, 30, 90, 365):
                cache.delete(cls._clave_cache(tipo, dias))
