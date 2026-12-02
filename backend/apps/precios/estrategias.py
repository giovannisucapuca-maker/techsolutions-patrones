"""PATRÓN STRATEGY – Políticas de precios intercambiables (RF9).

- Strategy:          EstrategiaPrecio (interfaz: calcular).
- ConcreteStrategy:  PrecioEstandar, PrecioDescuentoPorcentual, PrecioDinamico.
- Context:           CalculadoraPrecios (usa la estrategia sin saber cuál es).

Cada algoritmo de precio está en su propia clase. El contexto no tiene
if/elif por tipo de política: para agregar una nueva (ej. "precio por
volumen") basta con crear otra clase y registrarla con
@registrar_estrategia; nada más cambia (GRASP Variaciones Protegidas).
"""
from abc import ABC, abstractmethod
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

CENTIMOS = Decimal("0.01")


def redondear(valor: Decimal) -> Decimal:
    return Decimal(valor).quantize(CENTIMOS, rounding=ROUND_HALF_UP)


class EstrategiaPrecio(ABC):
    codigo: str = ""
    nombre: str = ""

    @abstractmethod
    def calcular(self, producto) -> Decimal:
        ...

    def detalle(self, producto) -> str:
        return self.nombre


# ---------- Registro de estrategias (extensible) ----------
REGISTRO: dict[str, type[EstrategiaPrecio]] = {}


def registrar_estrategia(clase: type[EstrategiaPrecio]) -> type[EstrategiaPrecio]:
    REGISTRO[clase.codigo] = clase
    return clase


@registrar_estrategia
class PrecioEstandar(EstrategiaPrecio):
    codigo = "ESTANDAR"
    nombre = "Precio estándar"

    def __init__(self, **_):
        pass

    def calcular(self, producto) -> Decimal:
        return redondear(producto.precio_base)


@registrar_estrategia
class PrecioDescuentoPorcentual(EstrategiaPrecio):
    codigo = "DESCUENTO"
    nombre = "Precio con descuento porcentual"

    def __init__(self, porcentaje_descuento=Decimal("10"), **_):
        porcentaje = Decimal(str(porcentaje_descuento))
        if not Decimal("0") <= porcentaje <= Decimal("90"):
            raise ValueError("El descuento debe estar entre 0% y 90%")
        self.porcentaje = porcentaje

    def calcular(self, producto) -> Decimal:
        return redondear(producto.precio_base * (1 - self.porcentaje / 100))

    def detalle(self, producto) -> str:
        return f"{self.nombre}: -{self.porcentaje}%"


@registrar_estrategia
class PrecioDinamico(EstrategiaPrecio):
    """Ajuste por DEMANDA (stock escaso) y por TEMPORADA (meses de alta venta)."""
    codigo = "DINAMICO"
    nombre = "Precio dinámico (demanda y temporada)"

    def __init__(self, recargo_demanda=Decimal("10"), recargo_temporada=Decimal("15"),
                 meses_temporada_alta="7,12", fecha: date | None = None, **_):
        self.recargo_demanda = Decimal(str(recargo_demanda))
        self.recargo_temporada = Decimal(str(recargo_temporada))
        self.meses_alta = {int(m) for m in str(meses_temporada_alta).split(",") if m.strip()}
        self.fecha = fecha or date.today()

    def demanda_alta(self, producto) -> bool:
        """Hay alta demanda cuando queda poco stock (hasta el doble del mínimo)."""
        return producto.stock <= producto.stock_minimo * 2

    def temporada_alta(self) -> bool:
        return self.fecha.month in self.meses_alta

    def calcular(self, producto) -> Decimal:
        factor = Decimal("1")
        if self.demanda_alta(producto):
            factor += self.recargo_demanda / 100
        if self.temporada_alta():
            factor += self.recargo_temporada / 100
        return redondear(producto.precio_base * factor)

    def detalle(self, producto) -> str:
        ajustes = []
        if self.demanda_alta(producto):
            ajustes.append(f"+{self.recargo_demanda}% demanda")
        if self.temporada_alta():
            ajustes.append(f"+{self.recargo_temporada}% temporada")
        return f"{self.nombre}: {', '.join(ajustes) or 'sin ajustes'}"


class CalculadoraPrecios:
    """Context: delega el cálculo en la estrategia que tenga asignada."""

    def __init__(self, estrategia: EstrategiaPrecio):
        self._estrategia = estrategia

    def cambiar_estrategia(self, estrategia: EstrategiaPrecio) -> None:
        self._estrategia = estrategia

    @property
    def estrategia(self) -> EstrategiaPrecio:
        return self._estrategia

    def precio(self, producto) -> Decimal:
        return self._estrategia.calcular(producto)

    def detalle(self, producto) -> str:
        return self._estrategia.detalle(producto)


def crear_estrategia(codigo: str, **parametros) -> EstrategiaPrecio:
    try:
        return REGISTRO[codigo](**parametros)
    except KeyError:
        raise ValueError(f"Estrategia desconocida: {codigo}")
