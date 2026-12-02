// Mi perfil: datos personales, cambio de contraseña, resumen de compras y permisos del rol.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import { error, exito } from "../servicios/alertas";
import { api, guardarToken } from "../servicios/api";
import { fecha, soles } from "../servicios/formato";

const PERMISOS = {
  ver_reportes: "Ver reportes financieros completos (RF4)",
  recibe_alertas: "Recibir alertas de stock bajo (RF5)",
  gestiona_inventario: "Configurar mínimos y registrar movimientos de stock (RF6)",
  gestiona_pedidos: "Gestionar pedidos: procesar, descuentos, deshacer y restaurar (RF7–RF8)",
  es_admin: "Configurar pasarelas y política de precios (RF2, RF10)",
};

function CampoClave({ id, etiqueta, valor, onChange }) {
  const [ver, setVer] = useState(false);
  return (
    <div className="mb-3">
      <label className="form-label small" htmlFor={id}>{etiqueta}</label>
      <div className="input-group">
        <input id={id} type={ver ? "text" : "password"} className="form-control" value={valor}
               onChange={(e) => onChange(e.target.value)} autoComplete="new-password" required />
        <button type="button" className="btn btn-outline-secondary" onClick={() => setVer((v) => !v)}
                aria-label={ver ? "Ocultar contraseña" : "Mostrar contraseña"}>
          <i className={`bi ${ver ? "bi-eye-slash" : "bi-eye"}`}></i>
        </button>
      </div>
    </div>
  );
}

export default function Perfil() {
  const { usuario, setUsuario } = useAuth();
  const [perfil, setPerfil] = useState(null);
  const [form, setForm] = useState({ first_name: "", last_name: "", email: "" });
  const [claves, setClaves] = useState({ actual: "", nueva: "", confirmacion: "" });
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    api.get("/auth/perfil/").then((p) => {
      setPerfil(p);
      setForm({ first_name: p.first_name, last_name: p.last_name, email: p.email });
    }).catch((e) => error(e.message));
  }, []);

  async function guardarDatos(e) {
    e.preventDefault();
    setGuardando(true);
    try {
      const p = await api.patch("/auth/perfil/", form);
      setPerfil(p);
      setUsuario({ ...usuario, nombre: p.nombre, first_name: p.first_name, last_name: p.last_name, email: p.email });
      exito("Tus datos fueron actualizados.");
    } catch (err) {
      error(err.message);
    } finally {
      setGuardando(false);
    }
  }

  async function cambiarClave(e) {
    e.preventDefault();
    try {
      const r = await api.post("/auth/cambiar-clave/", claves);
      guardarToken(r.token);                  // el token anterior quedó invalidado
      setClaves({ actual: "", nueva: "", confirmacion: "" });
      exito("Tu contraseña fue cambiada. Las demás sesiones abiertas se cerraron.", "Contraseña actualizada");
    } catch (err) {
      error(err.message, "No se pudo cambiar la contraseña");
    }
  }

  if (!perfil) return <div className="text-center p-5"><div className="spinner-border text-primary"></div></div>;
  const iniciales = perfil.nombre.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();
  const c = perfil.compras;

  return (
    <>
      <div className="ts-hero p-4 mb-4 d-flex align-items-center gap-3 flex-wrap">
        <div className="ts-avatar" style={{ width: 72, height: 72, fontSize: "1.6rem" }}>{iniciales}</div>
        <div>
          <h1 className="h3 mb-1">{perfil.nombre}</h1>
          <div className="opacity-75">
            @{perfil.username} · {perfil.rol_nombre} · Miembro desde {fecha(perfil.fecha_registro).split(",")[0]}
          </div>
        </div>
      </div>

      <div className="row g-3 mb-3">
        {[["Pedidos", c.pedidos, "bi-receipt", "primary"], ["Pagados", c.pagados, "bi-cash-coin", "success"],
          ["Pendientes de pago", c.pendientes_de_pago, "bi-hourglass-split", "warning"],
          ["Total comprado", soles(c.total_comprado), "bi-bag-check", "info"]].map(([t, v, i, col]) => (
          <div className="col-sm-6 col-xl-3" key={t}>
            <div className="card ts-tarjeta h-100"><div className="card-body d-flex gap-3 align-items-center">
              <div className={`ts-icono bg-${col}-subtle text-${col}`}><i className={`bi ${i}`}></i></div>
              <div><div className="small text-muted">{t}</div><div className="fs-5 fw-semibold text-nowrap">{v}</div></div>
            </div></div>
          </div>
        ))}
      </div>
      {c.pendientes_de_pago > 0 && (
        <div className="alert alert-warning d-flex justify-content-between align-items-center">
          <span><i className="bi bi-exclamation-circle me-2"></i>Tienes {c.pendientes_de_pago} pedido(s) pendiente(s) de pago.</span>
          <Link to="/pedidos" className="btn btn-sm btn-warning">Ver mis pedidos</Link>
        </div>
      )}

      <div className="row g-3">
        <div className="col-lg-6">
          <form className="card ts-tarjeta h-100" onSubmit={guardarDatos}><div className="card-body">
            <h2 className="h6 mb-3"><i className="bi bi-person-vcard me-2"></i>Datos personales</h2>
            <div className="row g-2">
              <div className="col-sm-6">
                <label className="form-label small" htmlFor="nombre">Nombre</label>
                <input id="nombre" className="form-control" value={form.first_name} required
                       onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
              </div>
              <div className="col-sm-6">
                <label className="form-label small" htmlFor="apellido">Apellido</label>
                <input id="apellido" className="form-control" value={form.last_name}
                       onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
              </div>
              <div className="col-12">
                <label className="form-label small" htmlFor="correo">Correo electrónico</label>
                <input id="correo" type="email" className="form-control" value={form.email} placeholder="tucorreo@ejemplo.com"
                       onChange={(e) => setForm({ ...form, email: e.target.value })} />
              </div>
              <div className="col-12">
                <label className="form-label small">Usuario y rol</label>
                <input className="form-control" value={`${perfil.username} · ${perfil.rol_nombre}`} disabled />
                <div className="form-text">El rol solo lo puede cambiar el administrador.</div>
              </div>
            </div>
            <button className="btn btn-primary mt-3" disabled={guardando}><i className="bi bi-save me-1"></i>Guardar cambios</button>
            <div className="small text-muted mt-3">Último acceso: {fecha(perfil.ultimo_acceso)}</div>
          </div></form>
        </div>

        <div className="col-lg-6">
          <form className="card ts-tarjeta mb-3" onSubmit={cambiarClave}><div className="card-body">
            <h2 className="h6 mb-3"><i className="bi bi-shield-lock me-2"></i>Cambiar contraseña</h2>
            <CampoClave id="actual" etiqueta="Contraseña actual" valor={claves.actual}
                        onChange={(v) => setClaves({ ...claves, actual: v })} />
            <CampoClave id="nueva" etiqueta="Nueva contraseña (mínimo 8 caracteres)" valor={claves.nueva}
                        onChange={(v) => setClaves({ ...claves, nueva: v })} />
            <CampoClave id="confirmacion" etiqueta="Repite la nueva contraseña" valor={claves.confirmacion}
                        onChange={(v) => setClaves({ ...claves, confirmacion: v })} />
            {claves.confirmacion && claves.nueva !== claves.confirmacion && (
              <div className="text-danger small mb-2">Las contraseñas no coinciden.</div>
            )}
            <button className="btn btn-outline-primary"><i className="bi bi-key me-1"></i>Actualizar contraseña</button>
          </div></form>

          <div className="card ts-tarjeta"><div className="card-body">
            <h2 className="h6 mb-3"><i className="bi bi-person-badge me-2"></i>Lo que puede hacer tu rol</h2>
            <ul className="list-unstyled mb-0 small">
              <li className="mb-1"><i className="bi bi-check-circle-fill text-success me-2"></i>Ver catálogo, crear y pagar pedidos</li>
              {Object.entries(PERMISOS).map(([clave, texto]) => (
                <li key={clave} className="mb-1">
                  <i className={`bi ${perfil.permisos[clave] ? "bi-check-circle-fill text-success" : "bi-x-circle text-muted"} me-2`}></i>
                  <span className={perfil.permisos[clave] ? "" : "text-muted"}>{texto}</span>
                </li>
              ))}
            </ul>
          </div></div>
        </div>
      </div>
    </>
  );
}
