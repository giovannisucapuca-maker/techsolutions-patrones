from django.contrib import admin

from .models import ConfiguracionPrecios


@admin.register(ConfiguracionPrecios)
class ConfiguracionPreciosAdmin(admin.ModelAdmin):
    list_display = ("estrategia", "porcentaje_descuento", "recargo_demanda", "recargo_temporada",
                    "meses_temporada_alta", "actualizado")
