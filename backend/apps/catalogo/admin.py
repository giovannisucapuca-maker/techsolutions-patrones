from django.contrib import admin

from .models import Categoria, Producto

admin.site.register(Categoria)


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "categoria", "precio_base", "stock", "stock_minimo")
    list_filter = ("categoria", "activo")
    search_fields = ("codigo", "nombre")
    list_editable = ("stock_minimo",)   # RF6: editar el mínimo desde la lista
