from django.apps import AppConfig


class PagosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.pagos"

    def ready(self):
        # Registra el adaptador de Mercado Pago (@registrar_pasarela) al iniciar Django
        from . import adaptador_mercadopago  # noqa: F401
