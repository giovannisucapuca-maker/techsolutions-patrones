"""Consulta de DNI para registrar clientes al momento de la venta.

Patrones:
- ADAPTER: ConsultaDNI es la interfaz que usa el sistema. DecolectaAdapter y
  ApiPeruAdapter traducen dos APIs externas distintas (datos RENIEC) a DatosPersona;
  ConsultaDNISimulada responde igual pero sin internet (demo y pruebas).
- PROXY: ProxyConsultaDNI agrega caché (24 h) delante del servicio real:
  si se busca el mismo DNI otra vez, no se vuelve a llamar a la API.
- GRASP Variaciones Protegidas: cambiar de proveedor solo cambia un adaptador.

Protección de datos personales (Ley 29733): solo se usan DNI y nombres, y
la consulta solo la puede hacer el personal de ventas.
"""
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass

import requests
from django.conf import settings
from django.core.cache import cache


class ErrorConsultaDNI(Exception):
    """El servicio no respondió o el token es inválido (no es 'DNI no encontrado')."""


@dataclass(frozen=True)
class DatosPersona:
    dni: str
    nombres: str
    apellido_paterno: str
    apellido_materno: str

    @property
    def apellidos(self) -> str:
        return f"{self.apellido_paterno} {self.apellido_materno}".strip()

    def como_dict(self) -> dict:
        return {**asdict(self), "apellidos": self.apellidos,
                "nombre_completo": f"{self.nombres} {self.apellidos}".strip()}


def dni_valido(dni: str) -> bool:
    return isinstance(dni, str) and len(dni) == 8 and dni.isdigit()


class ConsultaDNI(ABC):
    """Target: lo único que conoce el resto del sistema."""
    fuente = ""

    @abstractmethod
    def consultar(self, dni: str) -> DatosPersona | None:
        """Devuelve la persona, None si el DNI no existe, o lanza ErrorConsultaDNI."""


class DecolectaAdapter(ConsultaDNI):
    """Adapter de la API de Decolecta: GET /v1/reniec/dni?numero=XXXXXXXX (token Bearer)."""
    fuente = "RENIEC (Decolecta)"
    URL = "https://api.decolecta.com/v1/reniec/dni"

    def __init__(self, token: str, http=requests):
        self.token = token
        self.http = http                     # se puede inyectar uno falso en las pruebas

    def consultar(self, dni: str) -> DatosPersona | None:
        try:
            r = self.http.get(self.URL, params={"numero": dni}, timeout=8,
                              headers={"Authorization": f"Bearer {self.token}", "Accept": "application/json"})
        except requests.RequestException as e:
            raise ErrorConsultaDNI("No se pudo conectar con el servicio de DNI") from e
        if r.status_code in (400, 404, 422):
            return None
        if r.status_code in (401, 403):
            raise ErrorConsultaDNI("Token de consulta DNI inválido o sin saldo")
        if r.status_code != 200:
            raise ErrorConsultaDNI(f"El servicio de DNI respondió con error {r.status_code}")
        d = r.json()
        if not d.get("first_name"):
            return None
        # Traducción: formato Decolecta -> DatosPersona
        return DatosPersona(dni=str(d.get("document_number") or dni), nombres=d["first_name"].title(),
                            apellido_paterno=(d.get("first_last_name") or "").title(),
                            apellido_materno=(d.get("second_last_name") or "").title())


class ApiPeruAdapter(ConsultaDNI):
    """Adapter de APIPeru: POST /api/dni {"dni": "..."} (token Bearer).
    Se usa el dominio apiperu.dev porque está permitido en el plan gratuito de PythonAnywhere."""
    fuente = "RENIEC (APIPeru)"
    URL = "https://apiperu.dev/api/dni"

    def __init__(self, token: str, http=requests):
        self.token = token
        self.http = http

    def consultar(self, dni: str) -> DatosPersona | None:
        try:
            r = self.http.post(self.URL, json={"dni": dni}, timeout=8,
                               headers={"Authorization": f"Bearer {self.token}", "Accept": "application/json"})
        except requests.RequestException as e:
            raise ErrorConsultaDNI("No se pudo conectar con el servicio de DNI") from e
        if r.status_code in (400, 404, 422):
            return None
        if r.status_code in (401, 402, 403):
            raise ErrorConsultaDNI("Token de consulta DNI inválido o sin saldo")
        if r.status_code != 200:
            raise ErrorConsultaDNI(f"El servicio de DNI respondió con error {r.status_code}")
        cuerpo = r.json()
        d = cuerpo.get("data") or {}
        if not cuerpo.get("success") or not d.get("nombres"):
            return None
        # Traducción: formato APIPeru -> DatosPersona (el mismo que devuelve Decolecta)
        return DatosPersona(dni=str(d.get("numero") or dni), nombres=d["nombres"].title(),
                            apellido_paterno=(d.get("apellido_paterno") or "").title(),
                            apellido_materno=(d.get("apellido_materno") or "").title())


class ConsultaDNISimulada(ConsultaDNI):
    """Responde con personas FICTICIAS de demostración (sin internet ni token)."""
    fuente = "Simulada (demo)"
    PERSONAS = {
        "70000001": ("Luis Alberto", "Ramírez", "Quispe"),
        "70000002": ("María Elena", "Torres", "Huamán"),
        "70000003": ("Jorge Luis", "Mendoza", "Flores"),
        "70000004": ("Rosa Angélica", "Castillo", "Vargas"),
        "70000005": ("Carlos Andrés", "Paredes", "Rojas"),
    }

    def consultar(self, dni: str) -> DatosPersona | None:
        datos = self.PERSONAS.get(dni)
        return DatosPersona(dni, *datos) if datos else None


class ProxyConsultaDNI(ConsultaDNI):
    """Proxy con caché: misma interfaz, pero recuerda las consultas por 24 horas."""
    SEGUNDOS = 60 * 60 * 24

    def __init__(self, real: ConsultaDNI):
        self.real = real
        self.fuente = real.fuente

    def consultar(self, dni: str) -> DatosPersona | None:
        clave = f"dni:{self.real.__class__.__name__}:{dni}"
        guardado = cache.get(clave)
        if guardado is not None:
            return DatosPersona(**guardado) if guardado else None
        persona = self.real.consultar(dni)          # si falla, no se guarda nada
        cache.set(clave, asdict(persona) if persona else {}, self.SEGUNDOS)
        return persona


def servicio_dni() -> ConsultaDNI:
    """Fábrica (GRASP Creador): elige el adaptador según el .env y lo envuelve en el Proxy.
    - DNI_PROVEEDOR=apiperu   -> APIPeru (necesita APIPERU_TOKEN)
    - DNI_PROVEEDOR=decolecta -> Decolecta (necesita DECOLECTA_TOKEN)
    - sin DNI_PROVEEDOR: usa el primero que tenga token; si ninguno, el simulado."""
    proveedor = settings.DNI_PROVEEDOR.lower()
    if proveedor == "apiperu" or (not proveedor and settings.APIPERU_TOKEN and not settings.DECOLECTA_TOKEN):
        real = ApiPeruAdapter(settings.APIPERU_TOKEN) if settings.APIPERU_TOKEN else ConsultaDNISimulada()
    elif settings.DECOLECTA_TOKEN and proveedor in ("", "decolecta"):
        real = DecolectaAdapter(settings.DECOLECTA_TOKEN)
    else:
        real = ConsultaDNISimulada()
    return ProxyConsultaDNI(real)
