"""Servicio de precios: conecta la configuración (RF10) con Strategy (RF9).

GRASP Fabricación Pura / Controlador: arma la estrategia según la
configuración guardada y se la entrega a la CalculadoraPrecios.
Los demás módulos (pedidos, catálogo) solo llaman a precio_de().
"""
from decimal import Decimal

from .estrategias import REGISTRO, CalculadoraPrecios, crear_estrategia
from .models import ConfiguracionPrecios


class ServicioPrecios:

    @staticmethod
    def calculadora(fecha=None) -> CalculadoraPrecios:
        config = ConfiguracionPrecios.actual()
        parametros = config.parametros()
        if fecha:
            parametros["fecha"] = fecha
        return CalculadoraPrecios(crear_estrategia(config.estrategia, **parametros))

    @classmethod
    def precio_de(cls, producto) -> Decimal:
        return cls.calculadora().precio(producto)

    @staticmethod
    def cambiar_estrategia(codigo: str, usuario=None, **parametros) -> ConfiguracionPrecios:
        config = ConfiguracionPrecios.actual()
        for campo, valor in parametros.items():
            if valor is not None and hasattr(config, campo):
                setattr(config, campo, valor)
        crear_estrategia(codigo, **config.parametros())   # valida antes de guardar
        config.estrategia = codigo
        config.actualizado_por = usuario
        config.save()
        config.refresh_from_db()
        return config

    @staticmethod
    def simular(producto, fecha=None) -> list[dict]:
        """Precio del producto con TODAS las estrategias (para comparar)."""
        parametros = ConfiguracionPrecios.actual().parametros()
        if fecha:
            parametros["fecha"] = fecha
        resultado = []
        for codigo, clase in REGISTRO.items():
            calc = CalculadoraPrecios(clase(**parametros))
            resultado.append({"estrategia": codigo, "nombre": clase.nombre,
                              "precio": str(calc.precio(producto)), "detalle": calc.detalle(producto)})
        return resultado
