from decimal import Decimal

from rest_framework import serializers

from .adaptadores import RegistroPasarelas
from .models import ConfiguracionPasarela, Transaccion


class PasarelaSerializer(serializers.ModelSerializer):
    configurada = serializers.SerializerMethodField()
    datos_publicos = serializers.SerializerMethodField()

    class Meta:
        model = ConfiguracionPasarela
        fields = ["codigo", "nombre", "habilitada", "configurada", "datos_publicos", "actualizado"]
        read_only_fields = ["codigo", "nombre", "actualizado"]

    def get_configurada(self, obj) -> bool:
        return RegistroPasarelas.esta_configurada(obj.codigo)

    def get_datos_publicos(self, obj) -> dict:
        return RegistroPasarelas.datos_publicos(obj.codigo)


class SolicitudPagoSerializer(serializers.Serializer):
    pasarela = serializers.CharField()
    pedido_id = serializers.CharField(max_length=30)
    monto = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    celular = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)


class TransaccionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaccion
        fields = ["id", "pedido_id", "pasarela", "monto", "estado", "referencia", "mensaje", "fecha"]
