// Gestión de usuarios (solo Administrador): crear, editar, cambiar rol,
// activar / desactivar y restablecer contraseña. Las reglas de seguridad
// (no quedarse sin administradores, no desactivarse a uno mismo) las
// valida el backend; aquí solo se muestran sus mensajes.
import { useCallback, useEffect, useState } from "react";
import Swal from "sweetalert2";

import { useAuth } from "../context/AuthContext";
import { confirmar, error, exito, toast } from "../servicios/alertas";
import { api } from "../servicios/api";
import { fecha } from "../servicios/formato";

const COLOR_ROL = {
  ADMIN: "danger", GERENTE: "primary", CONTADOR: "info", COMPRAS: "warning", VENDEDOR: "success", CLIENTE: "secondary",
};
const VACIO = { username: "", first_name: "", last_name: "", email: "", dni: "", rol: "VENDEDOR", password: "" };

function iniciales(nombre) {
  return nombre.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();
}

function FormularioUsuario({ inicial, roles, onCerrar, onGuardado }) {
  const editando = Boolean(inicial.id);
  const [form, setForm] = useState({ ...VACIO, ...inicial, dni: inicial.dni || "" });
  const [verClave, setVerClave] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const cambiar = (campo) => (e) => setForm({ ...form, [campo]: e.target.value });

  // Reutiliza la búsqueda por DNI (API externa Decolecta / RENIEC) para llenar los nombres
  async function buscarDni() {
    if (!/^\d{8}$/.test(form.dni)) return error("El DNI debe tener 8 dígitos.");
    try {
      const r = await api.get(`/clientes/dni/${form.dni}/`);
      if (r.registrado) return error(`Ese DNI ya pertenece a ${r.cliente.nombre}.`, "DNI registrado");
      setForm({ ...form, first_name: r.persona.nombres, last_name: r.persona.apellidos });
      toast.fire({ icon: "success", title: `Datos de ${r.fuente}` });
    } catch (e) {
      error(e.message, "No se pudo consultar el DNI");
    }
  }

  async function guardar(e) {
    e.preventDefault();
    setGuardando(true);
    try {
      const datos = { first_name: form.first_name, last_name: form.last_name, email: form.email, dni: form.dni, rol: form.rol };
      const r = editando
        ? await api.patch(`/usuarios/${inicial.id}/`, datos)
        : await api.post("/usuarios/", { ...datos, username: form.username, password: form.password });
      exito(`${r.nombre} · ${r.rol_nombre}`, editando ? "Usuario actualizado" : "Usuario creado");
      onGuardado();
    } catch (err) {
      error(err.message, "No se pudo guardar");
    } finally {
      setGuardando(false);
    }
  }

  return (
    <>
      <div className="modal d-block" tabIndex="-1" role="dialog" aria-modal="true">
        <div className="modal-dialog modal-lg modal-dialog-centered">
          <form className="modal-content" onSubmit={guardar}>
            <div className="modal-header">
              <h2 className="modal-title h5">
                <i className={`bi ${editando ? "bi-pencil-square" : "bi-person-plus"} me-2`}></i>
                {editando ? `Editar a ${inicial.nombre}` : "Nuevo usuario"}
              </h2>
              <button type="button" className="btn-close" onClick={onCerrar} aria-label="Cerrar"></button>
            </div>
            <div className="modal-body">
              <div className="row g-3">
                <div className="col-md-6">
                  <label className="form-label small" htmlFor="u-username">Usuario (para iniciar sesión)</label>
                  <input id="u-username" className="form-control" value={form.username} onChange={cambiar("username")}
                         disabled={editando} required={!editando} placeholder="ej. valeria.rojas" />
                </div>
                <div className="col-md-6">
                  <label className="form-label small" htmlFor="u-dni">DNI</label>
                  <div className="input-group">
                    <input id="u-dni" className="form-control" value={form.dni} maxLength={8} inputMode="numeric"
                           onChange={(e) => setForm({ ...form, dni: e.target.value.replace(/\D/g, "") })} placeholder="8 dígitos" />
                    <button type="button" className="btn btn-outline-primary" onClick={buscarDni} title="Llenar nombres con el DNI">
                      <i className="bi bi-search"></i>
                    </button>
                  </div>
                </div>
                <div className="col-md-6">
                  <label className="form-label small" htmlFor="u-nombre">Nombres</label>
                  <input id="u-nombre" className="form-control" value={form.first_name} onChange={cambiar("first_name")} required />
                </div>
                <div className="col-md-6">
                  <label className="form-label small" htmlFor="u-apellido">Apellidos</label>
                  <input id="u-apellido" className="form-control" value={form.last_name} onChange={cambiar("last_name")} />
                </div>
                <div className="col-md-6">
                  <label className="form-label small" htmlFor="u-correo">Correo</label>
                  <input id="u-correo" type="email" className="form-control" value={form.email} onChange={cambiar("email")} />
                </div>
                <div className="col-md-6">
                  <label className="form-label small" htmlFor="u-rol">Rol</label>
                  <select id="u-rol" className="form-select" value={form.rol} onChange={cambiar("rol")}>
                    {roles.map((r) => <option key={r.codigo} value={r.codigo}>{r.nombre}</option>)}
                  </select>
                </div>
                {!editando && (
                  <div className="col-md-6">
                    <label className="form-label small" htmlFor="u-clave">Contraseña inicial (mínimo 8)</label>
                    <div className="input-group">
                      <input id="u-clave" type={verClave ? "text" : "password"} className="form-control" value={form.password}
                             onChange={cambiar("password")} required minLength={8} autoComplete="new-password" />
                      <button type="button" className="btn btn-outline-secondary" onClick={() => setVerClave((v) => !v)}
                              aria-label={verClave ? "Ocultar contraseña" : "Mostrar contraseña"}>
                        <i className={`bi ${verClave ? "bi-eye-slash" : "bi-eye"}`}></i>
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
            <div className="modal-footer">
              <button type="button" className="btn btn-outline-secondary" onClick={onCerrar}>Cancelar</button>
              <button className="btn btn-primary" disabled={guardando}>
                <i className="bi bi-save me-1"></i>{editando ? "Guardar cambios" : "Crear usuario"}
              </button>
            </div>
          </form>
        </div>
      </div>
      <div className="modal-backdrop show"></div>
    </>
  );
}

export default function Usuarios() {
  const { usuario: yo } = useAuth();
  const [datos, setDatos] = useState(null);
  const [filtros, setFiltros] = useState({ q: "", rol: "", activo: "" });
  const [busqueda, setBusqueda] = useState("");
  const [formulario, setFormulario] = useState(null);       // null | {} (nuevo) | usuario (editar)

  const cargar = useCallback(() => {
    const p = new URLSearchParams(Object.entries(filtros).filter(([, v]) => v !== ""));
    api.get(`/usuarios/?${p}`).then(setDatos).catch((e) => error(e.message));
  }, [filtros]);

  useEffect(() => { cargar(); }, [cargar]);

  async function cambiarEstado(u) {
    const desactivar = u.activo;
    const ok = await confirmar(
      desactivar ? `${u.nombre} ya no podrá iniciar sesión. Sus pedidos y datos se conservan.`
                 : `${u.nombre} podrá volver a iniciar sesión.`,
      desactivar ? "¿Desactivar usuario?" : "¿Activar usuario?", desactivar ? "Sí, desactivar" : "Sí, activar");
    if (!ok) return;
    try {
      await api.post(`/usuarios/${u.id}/estado/`, { activo: !u.activo });
      toast.fire({ icon: "success", title: `${u.nombre} ${desactivar ? "desactivado" : "activado"}` });
      cargar();
    } catch (e) {
      error(e.message, "No permitido");
    }
  }

  async function restablecerClave(u) {
    const { value } = await Swal.fire({
      title: "Restablecer contraseña",
      html: `<p class="small text-muted mb-2">${u.nombre} (@${u.username}). Sus sesiones abiertas se cerrarán.</p>
             <input id="sw-clave" type="password" class="form-control mb-2" placeholder="Nueva contraseña (mínimo 8)">
             <input id="sw-clave2" type="password" class="form-control" placeholder="Repite la contraseña">
             <div class="form-check text-start mt-2"><input id="sw-ver" type="checkbox" class="form-check-input">
             <label class="form-check-label small" for="sw-ver">Mostrar contraseñas</label></div>`,
      showCancelButton: true, confirmButtonText: "Restablecer", cancelButtonText: "Cancelar", confirmButtonColor: "#1d4ed8",
      didOpen: () => document.getElementById("sw-ver").addEventListener("change", (e) => {
        ["sw-clave", "sw-clave2"].forEach((id) => { document.getElementById(id).type = e.target.checked ? "text" : "password"; });
      }),
      preConfirm: () => {
        const a = document.getElementById("sw-clave").value;
        if (a.length < 8) return Swal.showValidationMessage("Mínimo 8 caracteres");
        if (a !== document.getElementById("sw-clave2").value) return Swal.showValidationMessage("Las contraseñas no coinciden");
        return a;
      },
    });
    if (!value) return;
    try {
      await api.post(`/usuarios/${u.id}/clave/`, { nueva: value });
      exito(`Comunica la nueva contraseña a ${u.nombre} por un medio seguro.`, "Contraseña restablecida");
      cargar();
    } catch (e) {
      error(e.message);
    }
  }

  if (!datos) return <div className="text-center p-5"><div className="spinner-border text-primary"></div></div>;

  return (
    <>
      <div className="d-flex justify-content-between align-items-end mb-3 flex-wrap gap-2">
        <div>
          <h1 className="h3 mb-0">Gestión de usuarios</h1>
          <small className="text-muted">Crea cuentas, asigna roles y controla el acceso al sistema.</small>
        </div>
        <button className="btn btn-primary" onClick={() => setFormulario({})}>
          <i className="bi bi-person-plus me-1"></i>Nuevo usuario
        </button>
      </div>

      {/* Usuarios activos por rol (clic para filtrar) */}
      <div className="row g-2 mb-3">
        {datos.roles.map((r) => (
          <div className="col-6 col-md-4 col-xl-2" key={r.codigo}>
            <button className={`card ts-tarjeta w-100 text-start ${filtros.rol === r.codigo ? `border-${COLOR_ROL[r.codigo]} border-2` : ""}`}
                    onClick={() => setFiltros({ ...filtros, rol: filtros.rol === r.codigo ? "" : r.codigo })}>
              <div className="card-body py-2">
                <div className={`small text-${COLOR_ROL[r.codigo]} fw-semibold text-truncate`}>{r.nombre}</div>
                <div className="fs-4 fw-semibold">{r.activos}</div>
              </div>
            </button>
          </div>
        ))}
      </div>

      <div className="card ts-tarjeta">
        <div className="card-body">
          <div className="d-flex flex-wrap gap-2 mb-3">
            <form className="input-group" style={{ maxWidth: 360 }}
                  onSubmit={(e) => { e.preventDefault(); setFiltros({ ...filtros, q: busqueda.trim() }); }}>
              <input className="form-control" placeholder="Nombre, usuario, correo o DNI" value={busqueda}
                     onChange={(e) => setBusqueda(e.target.value)} aria-label="Buscar usuario" />
              <button className="btn btn-primary"><i className="bi bi-search"></i></button>
            </form>
            <select className="form-select" style={{ maxWidth: 220 }} value={filtros.rol} aria-label="Rol"
                    onChange={(e) => setFiltros({ ...filtros, rol: e.target.value })}>
              <option value="">Todos los roles</option>
              {datos.roles.map((r) => <option key={r.codigo} value={r.codigo}>{r.nombre}</option>)}
            </select>
            <select className="form-select" style={{ maxWidth: 160 }} value={filtros.activo} aria-label="Estado"
                    onChange={(e) => setFiltros({ ...filtros, activo: e.target.value })}>
              <option value="">Todos</option><option value="1">Activos</option><option value="0">Inactivos</option>
            </select>
            {(filtros.q || filtros.rol || filtros.activo) && (
              <button className="btn btn-outline-secondary" onClick={() => { setFiltros({ q: "", rol: "", activo: "" }); setBusqueda(""); }}>
                Limpiar
              </button>
            )}
          </div>

          <div className="table-responsive">
            <table className="table align-middle mb-0">
              <thead><tr><th>Usuario</th><th>DNI</th><th>Rol</th><th>Último acceso</th><th className="text-center">Activo</th><th className="text-end">Acciones</th></tr></thead>
              <tbody>
                {datos.usuarios.length === 0 && (
                  <tr><td colSpan="6" className="text-center text-muted py-4">No hay usuarios con esos filtros.</td></tr>
                )}
                {datos.usuarios.map((u) => (
                  <tr key={u.id} className={u.activo ? "" : "opacity-50"}>
                    <td>
                      <div className="d-flex align-items-center gap-2">
                        <div className="ts-avatar">{iniciales(u.nombre)}</div>
                        <div className="lh-sm">
                          <div className="fw-semibold">{u.nombre}{u.id === yo.id && <span className="badge text-bg-light border ms-1">Tú</span>}</div>
                          <div className="small text-muted">@{u.username}{u.email ? ` · ${u.email}` : ""}</div>
                          {!u.puede_iniciar_sesion && <div className="small text-warning-emphasis">Sin contraseña (registrado en tienda)</div>}
                        </div>
                      </div>
                    </td>
                    <td>{u.dni || "—"}</td>
                    <td><span className={`badge text-bg-${COLOR_ROL[u.rol]}`}>{u.rol_nombre}</span></td>
                    <td className="small text-nowrap">{u.ultimo_acceso ? fecha(u.ultimo_acceso) : "Nunca"}</td>
                    <td className="text-center">
                      <div className="form-check form-switch d-inline-block mb-0">
                        <input className="form-check-input" type="checkbox" role="switch" checked={u.activo}
                               onChange={() => cambiarEstado(u)} disabled={u.id === yo.id}
                               aria-label={`${u.activo ? "Desactivar" : "Activar"} a ${u.nombre}`} />
                      </div>
                    </td>
                    <td className="text-end text-nowrap">
                      <button className="btn btn-sm btn-outline-primary me-1" onClick={() => setFormulario(u)} title="Editar">
                        <i className="bi bi-pencil"></i>
                      </button>
                      <button className="btn btn-sm btn-outline-secondary" onClick={() => restablecerClave(u)} title="Restablecer contraseña">
                        <i className="bi bi-key"></i>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {formulario && (
        <FormularioUsuario inicial={formulario} roles={datos.roles} onCerrar={() => setFormulario(null)}
                           onGuardado={() => { setFormulario(null); cargar(); }} />
      )}
    </>
  );
}
