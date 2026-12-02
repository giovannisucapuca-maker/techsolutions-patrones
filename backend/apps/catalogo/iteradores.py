"""PATRÓN ITERATOR – Recorrido del catálogo con filtros y paginación (RF11, RF12).

- Aggregate (colección):  ColeccionProductos. Guarda la estructura
                          interna (un QuerySet de Django) en un atributo
                          PRIVADO y nunca la entrega hacia afuera.
- Iterator:               IteradorCatalogo. Ofrece una forma uniforme de
                          recorrer: página por página (siguiente,
                          anterior, ir_a_pagina) o producto por producto
                          (for producto in iterador).
- Cliente:                la vista / la interfaz. Solo conoce el
                          iterador; no sabe si los datos vienen de una
                          lista, de MySQL, de SQLite o de una API (RF12).

Eficiencia: el iterador es PEREZOSO. Solo pide a la base de datos los
productos de la página que se está viendo (LIMIT/OFFSET), nunca carga
el catálogo completo en memoria.
"""
from dataclasses import dataclass
from decimal import Decimal
from math import ceil

from django.db.models import Q

from .models import Producto

ORDENES = {
    "nombre": "nombre",
    "precio": "precio_base",
    "-precio": "-precio_base",
    "stock": "-stock",
}


@dataclass(frozen=True)
class FiltroCatalogo:
    texto: str = ""
    categoria_id: int | None = None
    precio_min: Decimal | None = None
    precio_max: Decimal | None = None
    solo_disponibles: bool = False
    orden: str = "nombre"


@dataclass(frozen=True)
class Pagina:
    numero: int
    total_paginas: int
    total_productos: int
    productos: list

    @property
    def tiene_siguiente(self) -> bool:
        return self.numero < self.total_paginas

    @property
    def tiene_anterior(self) -> bool:
        return self.numero > 1


class IteradorCatalogo:
    """Iterator: recorre la colección sin exponer cómo está guardada."""

    def __init__(self, consulta, tamano_pagina: int):
        self.__consulta = consulta            # privado: el cliente no lo ve
        self.tamano_pagina = tamano_pagina
        self._pagina_actual = 0
        self._total = None

    # ---------- Información ----------
    @property
    def total_productos(self) -> int:
        if self._total is None:                # se cuenta una sola vez (perezoso)
            self._total = self.__consulta.count()
        return self._total

    @property
    def total_paginas(self) -> int:
        return max(1, ceil(self.total_productos / self.tamano_pagina))

    @property
    def pagina_actual(self) -> int:
        return self._pagina_actual

    # ---------- Navegación por páginas ----------
    def ir_a_pagina(self, numero: int) -> Pagina:
        numero = min(max(1, numero), self.total_paginas)
        inicio = (numero - 1) * self.tamano_pagina
        productos = list(self.__consulta[inicio:inicio + self.tamano_pagina])   # LIMIT / OFFSET
        self._pagina_actual = numero
        return Pagina(numero, self.total_paginas, self.total_productos, productos)

    def tiene_siguiente(self) -> bool:
        return self._pagina_actual < self.total_paginas

    def tiene_anterior(self) -> bool:
        return self._pagina_actual > 1

    def siguiente(self) -> Pagina:
        if not self.tiene_siguiente():
            raise StopIteration("No hay más páginas")
        return self.ir_a_pagina(self._pagina_actual + 1)

    def anterior(self) -> Pagina:
        if not self.tiene_anterior():
            raise StopIteration("Ya está en la primera página")
        return self.ir_a_pagina(self._pagina_actual - 1)

    def reiniciar(self) -> None:
        self._pagina_actual = 0

    # ---------- Recorrido elemento por elemento (protocolo de Python) ----------
    def __iter__(self):
        self.reiniciar()
        while self.tiene_siguiente():
            yield from self.siguiente().productos


class ColeccionProductos:
    """Aggregate: crea iteradores; la estructura interna queda oculta."""

    def __init__(self, solo_activos: bool = True):
        qs = Producto.objects.select_related("categoria")
        self.__productos = qs.filter(activo=True) if solo_activos else qs

    def crear_iterador(self, filtro: FiltroCatalogo | None = None,
                       tamano_pagina: int = 6) -> IteradorCatalogo:
        if not 1 <= tamano_pagina <= 50:
            raise ValueError("El tamaño de página debe estar entre 1 y 50")
        filtro = filtro or FiltroCatalogo()
        consulta = self.__productos
        if filtro.texto:
            consulta = consulta.filter(Q(nombre__icontains=filtro.texto) | Q(codigo__icontains=filtro.texto))
        if filtro.categoria_id:
            consulta = consulta.filter(categoria_id=filtro.categoria_id)
        if filtro.precio_min is not None:
            consulta = consulta.filter(precio_base__gte=filtro.precio_min)
        if filtro.precio_max is not None:
            consulta = consulta.filter(precio_base__lte=filtro.precio_max)
        if filtro.solo_disponibles:
            consulta = consulta.filter(stock__gt=0)
        orden = ORDENES.get(filtro.orden, "nombre")
        return IteradorCatalogo(consulta.order_by(orden, "id"), tamano_pagina)
