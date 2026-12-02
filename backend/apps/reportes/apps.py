from django.apps import AppConfig


class ReportesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.reportes"

    def ready(self):
        # Cuando se registra un pago, la caché de reportes queda desactualizada.
        # Se escucha la señal desde aquí para que el módulo de pagos
        # no dependa del módulo de reportes (bajo acoplamiento).
        from django.db.models.signals import post_save

        from apps.catalogo.models import Producto
        from apps.pagos.models import Transaccion

        from .servicios import ProxyReportes

        def invalidar(sender, **kwargs):
            ProxyReportes.invalidar_cache()

        post_save.connect(invalidar, sender=Transaccion, dispatch_uid="reportes_inv_transaccion")
        post_save.connect(invalidar, sender=Producto, dispatch_uid="reportes_inv_producto")
