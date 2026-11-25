// Pedidos – patrones COMMAND, MEMENTO y STATE (RF7, RF8) + pago con ADAPTER (RF1).
// - Los botones que se muestran salen de "acciones_permitidas", que el
//   backend calcula según el ESTADO actual del pedido (State).
// - Cada botón envía un COMANDO; el historial muestra todos los comandos.
// - "Deshacer" y "Restaurar" usan los MEMENTOS guardados.
import { useCallback, useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import Swal from "sweetalert2";

import EstadoBadge from "../componentes/EstadoBadge";
import { useAuth } from "../context/AuthContext";
import { confirmar, error, exito, toast } from "../servicios/alertas";
import { api } from "../servicios/api";
import { fecha, soles } from "../servicios/formato";

const FILTROS = ["", "CREADO", "PROCESADO", "CANCELADO"];

export default function Pedidos() {
  const { usuario } = useAuth();
  const gestiona = usuario.permisos.gestiona_pedidos;
  const location = useLocation();
  const [filtro, setFiltro] = useState("");
  const [pedidos, setPedidos] = useState([]);
  const [seleccionado, setSeleccionado] = useState(location.state?.abrir || null);
  const [detalle, setDetalle] = useState(null);
  const [historial, setHistorial] = useState([]);
  const [pagos, setPagos] = useState([]);

  const cargarLista = useCallback(() => {
    api.get(`/pedidos/${filtro ? `?estado=${filtro}` : ""}`).then(setPedidos).catch((e) => error(e.message));
  }, [filtro]);

  const cargarDetalle = useCallback(async (id) => {
    if (!id) return;
    const [d, h, t] = await Promise.all([
      api.get(`/pedidos/${id}/`), api.get(`/pedidos/${id}/historial/`), api.get("/pagos/transacciones/"),
    ]);
    setDetalle(d);
    setHistorial(h);
    setPagos(t.filter((x) => x.pedido_id === d.codigo));
  }, []);

  useEffect(() => { cargarLista(); }, [cargarLista]);
  useEffect(() => { cargarDetalle(seleccionado).catch((e) => error(e.message)); }, [seleccionado, cargarDetalle]);

  async function refrescar(mensaje) {
    if (mensaje) toast.fire({ icon: "success", title: mensaje });
    cargarLista();
    await cargarDetalle(detalle.id);
  }

  // ---------- COMMAND: cada acción es un comando enviado al invocador ----------
  async function ejecutar(accion) {
    let datos = {};
    if (accion === "procesar") {
      if (!(await confirmar("Se descontará el stock de cada producto.", "¿Procesar pedido?", "Sí, procesar"))) return;
    }
    if (accion === "cancelar") {
      const msg = detalle.estado === "PROCESADO" ? "El stock será devuelto al inventario." : "El pedido quedará anulado.";
      if (!(await confirmar(msg, "¿Cancelar pedido?", "Sí, cancelar"))) return;
    }
    if (accion === "aplicar_descuento") {
      const { value } = await Swal.fire({
        title: "Aplicar descuento", input: "number", inputLabel: "Porcentaje (0.01 a 50)",
        inputAttributes: { min: 0.01, max: 50, step: 0.01 }, showCancelButton: true,
        confirmButtonText: "Aplicar", cancelButtonText: "Cancelar", confirmButtonColor: "#1d3557",
        inputValidator: (v) => (!v || v <= 0 || v > 50) && "Ingresa un valor entre 0.01 y 50",
      });
      if (!value) return;
      datos = { porcentaje: value };
    }
    try {
      await api.post(`/pedidos/${detalle.id}/${accion}/`, datos);
      await refrescar("Acción ejecutada");
    } catch (e) {
      error(e.message, "No se pudo ejecutar la acción");
    }
  }

  // ---------- MEMENTO: deshacer y restaurar ----------
  async function deshacer() {
    if (!(await confirmar("Se revertirá la última acción realizada.", "¿Deshacer?", "Sí, deshacer"))) return;
    try {
      await api.post(`/pedidos/${detalle.id}/deshacer/`);
      await refrescar("Acción deshecha");
    } catch (e) {
      error(e.message);
    }
  }

  async function restaurar(registro) {
    if (!(await confirmar(`El pedido volverá al estado que tenía antes de: "${registro.descripcion}".`,
                          "¿Restaurar estado anterior?", "Sí, restaurar"))) return;
    try {
      await api.post(`/pedidos/${detalle.id}/restaurar/`, { registro_id: registro.id });
      await refrescar("Pedido restaurado");
    } catch (e) {
      error(e.message);
    }
  }

  // ---------- ADAPTER: pagar con PayPal, Yape o Plin ----------
  async function pagar() {
    let pasarelas;
    try {
      pasarelas = (await api.get("/pagos/pasarelas/")).filter((p) => p.habilitada);
    } catch (e) {
      return error(e.message);
    }
    if (pasarelas.length === 0) return error("No hay pasarelas de pago habilitadas.");

    const { value } = await Swal.fire({
      title: `Pagar ${soles(detalle.total)}`,
      html: `
        <select id="sw-pasarela" class="form-select mb-3">
          ${pasarelas.map((p) => `<option value="${p.codigo}">${p.nombre}</option>`).join("")}
        </select>
        <input id="sw-dato" class="form-control" placeholder="Celular (9 dígitos) o correo para PayPal">`,
      showCancelButton: true, confirmButtonText: "Pagar", cancelButtonText: "Cancelar", confirmButtonColor: "#1d3557",
      preConfirm: () => {
        const pasarela = document.getElementById("sw-pasarela").value;
        const dato = document.getElementById("sw-dato").value.trim();
        if (!dato) return Swal.showValidationMessage("Ingresa el celular o el correo");
        return pasarela === "PAYPAL" ? { pasarela, email: dato } : { pasarela, celular: dato };
      },
    });
    if (!value) return;
    try {
      const r = await api.post("/pagos/procesar/", { ...value, pedido_id: detalle.codigo, monto: detalle.total });
      await exito(`${r.mensaje}. Referencia: ${r.referencia}`, "Pago aprobado");
    } catch (e) {
      error(e.message, "Pago rechazado");
    }
    await cargarDetalle(detalle.id);
  }

  const BOTONES = {
    procesar: { texto: "Procesar", icono: "bi-gear", color: "success" },
    aplicar_descuento: { texto: "Descuento", icono: "bi-percent", color: "warning" },
    cancelar: { texto: "Cancelar", icono: "bi-x-circle", color: "danger" },
  };
  const pagado = pagos.some((p) => p.estado === "APROBADO");

  return (
    <>
      <div className="d-flex justify-content-between align-items-end mb-3">
        <h1 className="h3 mb-0">Pedidos</h1>
        <span className="badge text-bg-light border">Command · Memento · State · Adapter</span>
      </div>

      <div className="row g-3">
        {/* ---------- Lista ---------- */}
        <div className="col-lg-5">
          <div className="card ts-tarjeta">
            <div className="card-body">
              <div className="btn-group btn-group-sm mb-3 w-100">
                {FILTROS.map((f) => (
                  <button key={f} className={`btn ${filtro === f ? "btn-primary" : "btn-outline-primary"}`}
                          onClick={() => setFiltro(f)}>{f || "Todos"}</button>
                ))}
              </div>
              {pedidos.length === 0 && <p className="text-muted small">No hay pedidos. Créalos desde el Catálogo.</p>}
              <div className="list-group">
                {pedidos.map((p) => (
                  <button key={p.id} onClick={() => setSeleccionado(p.id)}
                          className={`list-group-item list-group-item-action d-flex justify-content-between align-items-center
                                      ${detalle?.id === p.id ? "active" : ""}`}>
                    <div>
                      <div className="fw-semibold">{p.codigo}</div>
                      <small className={detalle?.id === p.id ? "" : "text-muted"}>{fecha(p.creado)}</small>
                    </div>
                    <div className="text-end">
                      <EstadoBadge estado={p.estado} />
                      <div className="small mt-1">{soles(p.total)}</div>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* ---------- Detalle ---------- */}
        <div className="col-lg-7">
          {!detalle && <div className="alert alert-light border">Selecciona un pedido para ver su detalle.</div>}
          {detalle && (
            <div className="card ts-tarjeta">
              <div className="card-body">
                <div className="d-flex justify-content-between align-items-center mb-3">
                  <h2 className="h5 mb-0">{detalle.codigo} <EstadoBadge estado={detalle.estado} /></h2>
                  {pagado && <span className="badge text-bg-success"><i className="bi bi-cash-coin me-1"></i>Pagado</span>}
                </div>

                <table className="table table-sm">
                  <thead><tr><th>Producto</th><th className="text-center">Cant.</th><th className="text-end">P. unit.</th><th className="text-end">Subtotal</th></tr></thead>
                  <tbody>
                    {detalle.items.map((i) => (
                      <tr key={i.producto_id}>
                        <td>{i.producto}</td><td className="text-center">{i.cantidad}</td>
                        <td className="text-end">{soles(i.precio_unitario)}</td><td className="text-end">{soles(i.subtotal)}</td>
                      </tr>
                    ))}
                  </tbody>
                  <tfoot>
                    <tr><td colSpan="3" className="text-end">Subtotal</td><td className="text-end">{soles(detalle.subtotal)}</td></tr>
                    {Number(detalle.descuento_porcentaje) > 0 && (
                      <tr className="text-danger"><td colSpan="3" className="text-end">Descuento ({detalle.descuento_porcentaje}%)</td>
                        <td className="text-end">− {soles(detalle.monto_descuento)}</td></tr>
                    )}
                    <tr className="fw-bold"><td colSpan="3" className="text-end">Total</td><td className="text-end">{soles(detalle.total)}</td></tr>
                  </tfoot>
                </table>

                {/* Botones según el ESTADO (State) */}
                <div className="d-flex flex-wrap gap-2 mb-4">
                  {gestiona && !pagado && detalle.acciones_permitidas.filter((a) => BOTONES[a]).map((a) => (
                    <button key={a} className={`btn btn-${BOTONES[a].color} btn-sm`} onClick={() => ejecutar(a)}>
                      <i className={`bi ${BOTONES[a].icono} me-1`}></i>{BOTONES[a].texto}
                    </button>
                  ))}
                  {gestiona && !pagado && detalle.puede_deshacer && (
                    <button className="btn btn-outline-dark btn-sm" onClick={deshacer}>
                      <i className="bi bi-arrow-counterclockwise me-1"></i>Deshacer
                    </button>
                  )}
                  {detalle.estado === "PROCESADO" && !pagado && (
                    <button className="btn btn-primary btn-sm" onClick={pagar}>
                      <i className="bi bi-credit-card me-1"></i>Pagar
                    </button>
                  )}
                  {(pagado || detalle.acciones_permitidas.length === 0) && (
                    <span className="text-muted small">Este pedido no admite más acciones.</span>
                  )}
                </div>

                {/* Historial de COMANDOS con opción de restaurar (MEMENTO) */}
                <h3 className="h6"><i className="bi bi-clock-history me-1"></i>Historial de comandos</h3>
                <div className="table-responsive">
                  <table className="table table-sm align-middle small">
                    <thead><tr><th>#</th><th>Comando</th><th>Estado</th><th>Usuario</th><th>Fecha</th><th></th></tr></thead>
                    <tbody>
                      {historial.map((r, i) => (
                        <tr key={r.id} className={r.deshecho ? "text-decoration-line-through text-muted" : ""}>
                          <td>{i + 1}</td>
                          <td><b>{r.comando}</b><div className="text-muted">{r.descripcion}</div></td>
                          <td>{r.estado_antes || "—"} → {r.estado_despues}</td>
                          <td>{r.usuario}</td>
                          <td>{fecha(r.fecha)}</td>
                          <td>
                            {gestiona && !pagado && r.restaurable && !r.deshecho && (
                              <button className="btn btn-outline-secondary btn-sm" title="Volver al estado anterior a este comando"
                                      onClick={() => restaurar(r)}>
                                <i className="bi bi-arrow-return-left"></i>
                              </button>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {pagos.length > 0 && (
                  <>
                    <h3 className="h6 mt-3"><i className="bi bi-credit-card me-1"></i>Intentos de pago</h3>
                    <ul className="list-group list-group-flush small">
                      {pagos.map((t) => (
                        <li key={t.id} className="list-group-item d-flex justify-content-between">
                          <span>{t.pasarela} · {t.mensaje}</span>
                          <span className={t.estado === "APROBADO" ? "text-success" : "text-danger"}>{t.estado}</span>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}