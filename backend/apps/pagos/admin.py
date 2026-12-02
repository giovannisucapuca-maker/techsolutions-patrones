from django.contrib import admin

from .models import ConfiguracionPasarela, Transaccion


@admin.register(ConfiguracionPasarela)
class ConfiguracionPasarelaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "habilitada", "actualizado")
    list_editable = ("habilitada",)


@admin.register(Transaccion)
class TransaccionAdmin(admin.ModelAdmin):
    list_display = ("fecha", "pedido_id", "pasarela", "monto", "estado", "referencia")
    list_filter = ("pasarela", "estado")
