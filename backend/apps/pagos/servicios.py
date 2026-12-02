"""Servicio de pagos: el CLIENTE del patrón Adapter.

GRASP:
- Controlador / Fabricación Pura: coordina el caso de uso "Procesar pago".
- Bajo Acoplamiento: depende solo de PasarelaPago, nunca de un SDK.
- Polimorfismo: llama a procesar() sin preguntar qué pasarela es
  (no hay if/elif por proveedor).
"""
from dataclasses import replace
from decimal import Decimal

from .adaptadores import RegistroPasarelas
from .dominio import ResultadoPago, SolicitudPago
from .models import ConfiguracionPasarela, Transaccion


class PasarelaNoDisponible(Exception):
    pass


class ServicioPagos:

    @staticmethod
    def sincronizar_configuracion() -> None:
        """Crea la fila de configuración para cada adaptador registrado."""
        for codigo, nombre in RegistroPasarelas.disponibles().items():
            ConfiguracionPasarela.objects.get_or_create(codigo=codigo, defaults={"nombre": nombre})

    @classmethod
    def listar_pasarelas(cls, solo_habilitadas: bool = False):
        cls.sincronizar_configuracion()
        qs = ConfiguracionPasarela.objects.all()
        if not solo_habilitadas:
            return qs
        # Al cliente solo se le ofrecen las habilitadas y que tengan sus llaves configuradas
        return [c for c in qs.filter(habilitada=True) if RegistroPasarelas.esta_configurada(c.codigo)]

    @staticmethod
    def cambiar_estado(codigo: str, habilitada: bool) -> ConfiguracionPasarela:
        config = ConfiguracionPasarela.objects.get(codigo=codigo)
        config.habilitada = habilitada
        config.save()
        return config

    @classmethod
    def procesar_pago(cls, codigo: str, pedido_id: str, monto: Decimal,
                      datos_cliente: dict, usuario=None) -> ResultadoPago:
        cls.sincronizar_configuracion()
        if not ConfiguracionPasarela.objects.filter(codigo=codigo, habilitada=True).exists():
            raise PasarelaNoDisponible(f"La pasarela {codigo} no está habilitada")
        if not RegistroPasarelas.esta_configurada(codigo):
            raise PasarelaNoDisponible(f"La pasarela {codigo} no está configurada (faltan sus llaves en el .env)")

        pasarela = RegistroPasarelas.obtener(codigo)          # adaptador concreto
        resultado = pasarela.procesar(SolicitudPago(pedido_id, Decimal(monto), datos_cliente))
        resultado = replace(resultado, pasarela=codigo)

        Transaccion.objects.create(
            pedido_id=pedido_id, pasarela=codigo, monto=monto, estado=resultado.estado.value,
            referencia=resultado.referencia, mensaje=resultado.mensaje, usuario=usuario,
        )
        return resultado
