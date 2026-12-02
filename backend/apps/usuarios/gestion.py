"""Gestión de usuarios por el ADMINISTRADOR (crear, editar, cambiar rol,
activar / desactivar y restablecer contraseña).

GRASP:
- Controlador: estas vistas reciben las acciones del administrador.
- Experto en información: el Usuario sabe si es administrador; aquí solo se
  cuidan las reglas que involucran a VARIOS usuarios (no quedarse sin admins).

Reglas de seguridad:
- Solo el Administrador accede (permiso EsAdministrador).
- Nadie se quita a sí mismo el rol de admin ni se desactiva.
- Siempre debe quedar al menos un administrador activo.
- Al desactivar o restablecer la clave se cierran las sesiones del usuario.
"""
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Count, Q
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .consulta_dni import dni_valido
from .models import Rol, Usuario
from .permisos import EsAdministrador


def gestion_json(u: Usuario) -> dict:
    return {
        "id": u.id, "username": u.username, "nombre": u.nombre_visible(),
        "first_name": u.first_name, "last_name": u.last_name, "email": u.email, "dni": u.dni,
        "rol": u.rol, "rol_nombre": u.get_rol_display(), "activo": u.is_active,
        "puede_iniciar_sesion": u.has_usable_password(),
        "fecha_registro": u.date_joined, "ultimo_acceso": u.last_login,
    }


def _quedan_otros_admins(usuario: Usuario) -> bool:
    return Usuario.objects.filter(rol=Rol.ADMINISTRADOR, is_active=True).exclude(pk=usuario.pk).exists()


def _validar_datos(datos: dict, usuario: Usuario | None = None) -> tuple[dict, str | None]:
    """Valida y limpia los campos editables. Devuelve (limpios, error)."""
    limpios = {}
    if "first_name" in datos or usuario is None:
        nombre = str(datos.get("first_name", "")).strip()
        if not nombre:
            return {}, "El nombre es obligatorio"
        limpios["first_name"] = nombre[:150]
    if "last_name" in datos:
        limpios["last_name"] = str(datos.get("last_name", "")).strip()[:150]
    if "email" in datos:
        correo = str(datos.get("email", "")).strip()
        if correo:
            try:
                validate_email(correo)
            except ValidationError:
                return {}, "El correo no es válido"
        limpios["email"] = correo
    if "dni" in datos:
        dni = str(datos.get("dni") or "").strip()
        if dni and not dni_valido(dni):
            return {}, "El DNI debe tener 8 dígitos"
        if dni and Usuario.objects.filter(dni=dni).exclude(pk=getattr(usuario, "pk", None)).exists():
            return {}, "Ya existe otro usuario con ese DNI"
        limpios["dni"] = dni or None
    if "rol" in datos or usuario is None:
        rol = str(datos.get("rol", ""))
        if rol not in Rol.values:
            return {}, "Rol no válido"
        limpios["rol"] = rol
    return limpios, None


@api_view(["GET", "POST"])
@permission_classes([EsAdministrador])
def usuarios(request):
    """GET ?q=texto&rol=VENDEDOR&activo=1 -> lista · POST -> crea un usuario."""
    if request.method == "GET":
        qs = Usuario.objects.all()
        q = request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
                           | Q(email__icontains=q) | Q(dni__startswith=q))
        if request.query_params.get("rol") in Rol.values:
            qs = qs.filter(rol=request.query_params["rol"])
        if request.query_params.get("activo") in ("0", "1"):
            qs = qs.filter(is_active=request.query_params["activo"] == "1")
        conteo = {f["rol"]: f["n"] for f in Usuario.objects.filter(is_active=True).values("rol").annotate(n=Count("id"))}
        return Response({
            "usuarios": [gestion_json(u) for u in qs.order_by("rol", "first_name", "username")[:200]],
            "roles": [{"codigo": c, "nombre": n, "activos": conteo.get(c, 0)} for c, n in Rol.choices],
        })

    username = str(request.data.get("username", "")).strip().lower()
    if not username or not username.replace(".", "").replace("_", "").isalnum() or len(username) > 150:
        return Response({"detail": "Usuario inválido: usa letras, números, punto o guion bajo"}, status=400)
    if Usuario.objects.filter(username=username).exists():
        return Response({"detail": "Ese nombre de usuario ya existe"}, status=400)
    limpios, error = _validar_datos(request.data)
    if error:
        return Response({"detail": error}, status=400)
    clave = str(request.data.get("password", ""))
    nuevo = Usuario(username=username, **limpios)
    try:
        validate_password(clave, nuevo)
    except ValidationError as e:
        return Response({"detail": " ".join(e.messages)}, status=400)
    nuevo.set_password(clave)
    nuevo.is_staff = nuevo.is_superuser = nuevo.rol == Rol.ADMINISTRADOR
    nuevo.save()
    return Response(gestion_json(nuevo), status=201)


def _obtener(pk):
    return Usuario.objects.filter(pk=pk).first()


@api_view(["PATCH"])
@permission_classes([EsAdministrador])
def editar(request, pk):
    """PATCH {first_name, last_name, email, dni, rol}"""
    u = _obtener(pk)
    if u is None:
        return Response({"detail": "Usuario no encontrado"}, status=404)
    limpios, error = _validar_datos(request.data, u)
    if error:
        return Response({"detail": error}, status=400)
    if "rol" in limpios and u.rol == Rol.ADMINISTRADOR and limpios["rol"] != Rol.ADMINISTRADOR:
        if u.pk == request.user.pk:
            return Response({"detail": "No puedes quitarte a ti mismo el rol de administrador"}, status=400)
        if not _quedan_otros_admins(u):
            return Response({"detail": "Debe quedar al menos un administrador activo"}, status=400)
    for campo, valor in limpios.items():
        setattr(u, campo, valor)
    u.is_staff = u.is_superuser = u.rol == Rol.ADMINISTRADOR
    u.save()
    return Response(gestion_json(u))


@api_view(["POST"])
@permission_classes([EsAdministrador])
def cambiar_estado(request, pk):
    """POST {"activo": false} -> desactiva (ya no puede iniciar sesión; sus datos y pedidos se conservan)."""
    u = _obtener(pk)
    if u is None:
        return Response({"detail": "Usuario no encontrado"}, status=404)
    activo = bool(request.data.get("activo"))
    if not activo:
        if u.pk == request.user.pk:
            return Response({"detail": "No puedes desactivar tu propia cuenta"}, status=400)
        if u.rol == Rol.ADMINISTRADOR and not _quedan_otros_admins(u):
            return Response({"detail": "Debe quedar al menos un administrador activo"}, status=400)
        Token.objects.filter(user=u).delete()          # cierra sus sesiones abiertas
    u.is_active = activo
    u.save(update_fields=["is_active"])
    return Response(gestion_json(u))


@api_view(["POST"])
@permission_classes([EsAdministrador])
def restablecer_clave(request, pk):
    """POST {"nueva": "..."} -> fija una contraseña nueva y cierra las sesiones del usuario.
    También sirve para dar acceso a un cliente registrado en tienda (que no tenía clave)."""
    u = _obtener(pk)
    if u is None:
        return Response({"detail": "Usuario no encontrado"}, status=404)
    nueva = str(request.data.get("nueva", ""))
    try:
        validate_password(nueva, u)
    except ValidationError as e:
        return Response({"detail": " ".join(e.messages)}, status=400)
    u.set_password(nueva)
    u.save()
    Token.objects.filter(user=u).delete()
    return Response({**gestion_json(u), "detail": "Contraseña restablecida"})
