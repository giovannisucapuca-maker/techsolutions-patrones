from django.contrib import admin

from .models import MovimientoInventario, Notificacion


@admin.register(MovimientoInventario)
class MovimientoInventarioAdmin(admin.ModelAdmin):
    list_display = ("fecha", "producto", "tipo", "cantidad", "stock_anterior", "stock_resultante", "usuario")
    list_filter = ("tipo",)


@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ("fecha", "usuario", "mensaje", "leida")
    list_filter = ("leida",)
