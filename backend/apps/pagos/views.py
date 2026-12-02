"""API del módulo de pagos.

GRASP Controlador: las vistas solo reciben la petición HTTP, validan
el formato y delegan en ServicioPagos. No contienen lógica de negocio.
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.usuarios.permisos import EsAdministrador

from .models import Transaccion
from .serializers import PasarelaSerializer, SolicitudPagoSerializer, TransaccionSerializer
from .servicios import PasarelaNoDisponible, ServicioPagos


@api_view(["GET"])
def listar_pasarelas(request):
    """Administrador ve todas; los demás solo las habilitadas."""
    solo_habilitadas = not request.user.es_administrador()
    pasarelas = ServicioPagos.listar_pasarelas(solo_habilitadas=solo_habilitadas)
    return Response(PasarelaSerializer(pasarelas, many=True).data)


@api_view(["PATCH"])
@permission_classes([EsAdministrador])
def cambiar_estado_pasarela(request, codigo):
    """RF2: habilitar / deshabilitar una pasarela."""
    habilitada = request.data.get("habilitada")
    if not isinstance(habilitada, bool):
        return Response({"detail": "Envíe 'habilitada': true o false"}, status=400)
    config = ServicioPagos.cambiar_estado(codigo.upper(), habilitada)
    return Response(PasarelaSerializer(config).data)


@api_view(["POST"])
@permission_classes([EsAdministrador])
def procesar_pago(request):
    """Cobro directo para PROBAR una pasarela (solo administrador).
    Los pedidos se pagan con POST /api/pedidos/<id>/pagar/, donde el monto
    lo calcula el servidor."""
    datos = SolicitudPagoSerializer(data=request.data)
    datos.is_valid(raise_exception=True)
    d = datos.validated_data
    try:
        resultado = ServicioPagos.procesar_pago(
            codigo=d["pasarela"].upper(), pedido_id=d["pedido_id"], monto=d["monto"],
            datos_cliente={"celular": d.get("celular", ""), "email": d.get("email", "")},
            usuario=request.user,
        )
    except PasarelaNoDisponible as e:
        return Response({"detail": str(e)}, status=status.HTTP_409_CONFLICT)
    except ValueError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    codigo_http = status.HTTP_201_CREATED if resultado.aprobado else status.HTTP_402_PAYMENT_REQUIRED
    return Response({"estado": resultado.estado.value, "referencia": resultado.referencia,
                     "mensaje": resultado.mensaje}, status=codigo_http)


@api_view(["GET"])
def listar_transacciones(request):
    return Response(TransaccionSerializer(Transaccion.objects.all()[:50], many=True).data)
