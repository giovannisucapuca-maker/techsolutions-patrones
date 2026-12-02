from django.contrib import admin

from .models import AccesoReporte


@admin.register(AccesoReporte)
class AccesoReporteAdmin(admin.ModelAdmin):
    list_display = ("fecha", "usuario", "tipo", "permitido", "desde_cache")
    list_filter = ("permitido", "tipo", "desde_cache")
