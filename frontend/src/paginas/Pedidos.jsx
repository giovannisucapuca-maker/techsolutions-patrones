// Pedidos – patrones COMMAND, MEMENTO y STATE (RF7, RF8) + pago con ADAPTER (RF1).
// - Los botones salen de "acciones_usuario": lo que permite el ESTADO del
//   pedido (State) filtrado por el rol del usuario.
// - Cada botón envía un COMANDO; el historial muestra todos los comandos.
// - "Deshacer" y "Restaurar" usan los MEMENTOS guardados.
// - El cliente puede "Confirmar y pagar" sus pedidos en un solo paso.
import { useCallback, useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import Swal from "sweetalert2";

import EstadoBadge from "../componentes/EstadoBadge";
import { useAuth } from "../context/AuthContext";
import { confirmar, error, exito, toast } from "../servicios/alertas";
import { api } from "../servicios/api";
import { fecha, soles } from "../servicios/formato";
import { pedirDatosPago } from "../servicios/pago";

const FILTROS = ["", "CREADO", "PROCESADO", "PAGADO", "CANCELADO"];

export default function Pedidos() {
  const { usuario } = useAuth();
  const gestiona = usuario.permisos.gestiona_pedidos;
  const location = useLocation();
  const [filtro, setFiltro] = useState("");
  const [pedidos, setPedidos] = useState(null);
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
      if (!(await confirmar("Se reservará el stock de cada producto.", "¿Confirmar pedido?", "Sí, confirmar"))) return;
    }
    if (accion === "cancelar") {
      const msg = detalle.estado === "PROCESADO" ? "El stock será devuelto al inventario." : "El pedido quedará anulado.";
      if (!(await confirmar(msg, "¿Cancelar pedido?", "Sí, cancelar"))) return;
    }
    if (accion === "aplicar_descuento") {
      const { value } = await Swal.fire({
        title: "Aplicar descuento", input: "number", inputLabel: "Porcentaje (0.01 a 50)",
        inputAttributes: { min: 0.01, max: 50, step: 0.01 }, showCancelButton: true,
        confirmButtonText: "Aplicar", cancelButtonText: "Cancelar", confirmButtonColor: "#1d4ed8",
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

  // ---------- ADAPTER: pagar (o confirmar y pagar) ----------
  async function pagar(ruta) {
    let datos;
    try {
      datos = await pedirDatosPago(detalle.total);
    } catch (e) {
      return error(e.message);
    }
    if (!datos) return;
    try {
      const r = await api.post(`/pedidos/${detalle.id}/${ruta}/`, datos);
      await exito(`Boleta ${r.pago.comprobante} · Referencia ${r.pago.referencia}`, "¡Pago aprobado!");
    } catch (e) {
      error(e.message, e.status === 402 ? "Pago rechazado" : "No se pudo pagar");
    }
    cargarLista();
    await cargarDetalle(detalle.id);
  }

  // ---------- Boleta en PDF ----------
  async function descargarBoleta() {
    try {
      const nombre = await api.descargar(`/pedidos/${detalle.id}/boleta/`, `boleta_${detalle.pago.comprobante}.pdf`);
      toast.fire({ icon: "success", title: `Descargada: ${nombre}` });
    } catch (e) {
      error(e.message, "No se pudo descargar la boleta");
    }
  }

  const BOTONES = {
    procesar: { texto: gestiona ? "Procesar" : "Confirmar pedido", icono: "bi-check2-square", color: "success" },
    aplicar_descuento: { texto: "Descuento", icono: "bi-percent", color: "warning" },
    cancelar: { texto: "Cancelar", icono: "bi-x-circle", color: "outline-danger" },
  };
  const acciones = detalle?.acciones_usuario || [];
  const pagado = detalle?.estado === "PAGADO";

  return (
    <>
      <div className="d-flex justify-content-between align-items-end mb-3">
        <h1 className="h3 mb-0">{gestiona ? "Pedidos" : "Mis pedidos"}</h1>
        <span className="badge text-bg-light border">Command · Memento · State · Adapter</span>
      </div>

      <div className="row g-3">
        {/* ---------- Lista ---------- */}
        <div className="col-lg-5">
          <div className="card ts-tarjeta">
            <div className="card-body">
              <div className="btn-group btn-group-sm mb-3 w-100 flex-wrap">
                {FILTROS.map((f) => (
                  <button key={f} className={`btn ${filtro === f ? "btn-primary" : "btn-outline-primary"}`}
                          onClick={() => setFiltro(f)}>{f || "Todos"}</button>
                ))}
              </div>
              {pedidos === null && <div className="text-center p-4"><div className="spinner-border text-primary"></div></div>}
              {pedidos?.length === 0 && (
                <div className="ts-vacio">
                  <i className="bi bi-receipt"></i>
                  <span>{filtro ? `No hay pedidos en estado ${filtro}.` : "Todavía no hay pedidos."}</span>
                  <Link to="/catalogo" className="btn btn-primary btn-sm mt-2"><i className="bi bi-cart-plus me-1"></i>Ir al catálogo</Link>
                </div>
              )}
              <div className="list-group">
                {pedidos?.map((p) => (
                  <button key={p.id} onClick={() => setSeleccionado(p.id)}
                          className={`list-group-item list-group-item-action d-flex justify-content-between align-items-center
                                      ${detalle?.id === p.id ? "active" : ""}`}>
                    <div>
                      <div className="fw-semibold">{p.codigo}</div>
                      <small className={detalle?.id === p.id ? "" : "text-muted"}>
                        {fecha(p.creado)}{gestiona && p.cliente ? ` · ${p.cliente}` : ""}
                        {!gestiona && p.responsable ? ` · atendido por ${p.responsable}` : ""}
                      </small>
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
          {!detalle && (
            <div className="card ts-tarjeta"><div className="ts-vacio">
              <i className="bi bi-hand-index"></i><span>Selecciona un pedido para ver su detalle.</span>
            </div></div>
          )}
          {detalle && (
            <div className="card ts-tarjeta">
              <div className="card-body">
                <div className="d-flex justify-content-between align-items-center mb-3">
                  <h2 className="h5 mb-0">{detalle.codigo} <EstadoBadge estado={detalle.estado} /></h2>
                  <div className="small text-muted text-end">
                    <div><i className="bi bi-person me-1"></i>Cliente: <b>{detalle.cliente}</b>{detalle.cliente_dni ? ` · DNI ${detalle.cliente_dni}` : ""}</div>
                    <div><i className="bi bi-person-badge me-1"></i>{detalle.responsable ? <>Atendido por: <b>{detalle.responsable}</b></> : "Compra en línea"}</div>
                  </div>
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

                {pagado && (
                  <div className="alert alert-success d-flex justify-content-between align-items-center flex-wrap gap-2">
                    <div>
                      <i className="bi bi-receipt me-2"></i><b>Boleta {detalle.pago.comprobante}</b>
                      <div className="small">Pagado con {detalle.pago.pasarela} · Ref. {detalle.pago.referencia} · {fecha(detalle.pago.fecha)}</div>
                    </div>
                    <div className="d-flex align-items-center gap-3">
                      <span className="fs-5 fw-semibold">{soles(detalle.pago.monto)}</span>
                      <button className="btn btn-success btn-sm" onClick={descargarBoleta}>
                        <i className="bi bi-file-earmark-pdf me-1"></i>Descargar boleta
                      </button>
                    </div>
                  </div>
                )}
                {detalle.estado === "PROCESADO" && (
                  <div className="alert alert-warning small py-2"><i className="bi bi-hourglass-split me-1"></i>Pedido confirmado: stock reservado, pendiente de pago.</div>
                )}

                {/* Botones según el ESTADO (State) y el rol del usuario */}
                <div className="d-flex flex-wrap gap-2 mb-4">
                  {!gestiona && detalle.estado === "CREADO" && acciones.includes("procesar") && (
                    <button className="btn btn-primary btn-sm" onClick={() => pagar("checkout")}>
                      <i className="bi bi-bag-check me-1"></i>Confirmar y pagar
                    </button>
                  )}
                  {acciones.includes("pagar") && (
                    <button className="btn btn-primary btn-sm" onClick={() => pagar("pagar")}>
                      <i className="bi bi-credit-card me-1"></i>Pagar
                    </button>
                  )}
                  {acciones.filter((a) => BOTONES[a]).map((a) => (
                    <button key={a} className={`btn btn-${BOTONES[a].color} btn-sm`} onClick={() => ejecutar(a)}>
                      <i className={`bi ${BOTONES[a].icono} me-1`}></i>{BOTONES[a].texto}
                    </button>
                  ))}
                  {gestiona && detalle.puede_deshacer && (
                    <button className="btn btn-outline-dark btn-sm" onClick={deshacer}>
                      <i className="bi bi-arrow-counterclockwise me-1"></i>Deshacer
                    </button>
                  )}
                  {acciones.length === 0 && (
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
