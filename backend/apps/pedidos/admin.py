from django.contrib import admin

from .models import ItemPedido, Pedido, RegistroComando


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0


class RegistroComandoInline(admin.TabularInline):
    model = RegistroComando
    extra = 0
    readonly_fields = ("comando", "descripcion", "estado_antes", "estado_despues", "usuario", "deshecho", "fecha")
    exclude = ("memento",)
    can_delete = False


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("id", "cliente", "estado", "descuento_porcentaje", "creado")
    list_filter = ("estado",)
    inlines = [ItemPedidoInline, RegistroComandoInline]
