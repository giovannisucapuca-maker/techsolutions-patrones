// Reportes financieros – patrón PROXY (RF3, RF4).
// Todos pueden intentar abrir esta pantalla, pero el PROXY del backend
// solo entrega el reporte a Gerente o Contador. Además indica si el
// reporte vino de la CACHÉ o se calculó en ese momento.
import { useCallback, useEffect, useState } from "react";

import GraficoBarras from "../componentes/GraficoBarras";
import { accesoDenegado, error, toast } from "../servicios/alertas";
import { api } from "../servicios/api";
import { fecha, soles } from "../servicios/formato";

export default function Reportes() {
  const [tipo, setTipo] = useState("ventas");
  const [dias, setDias] = useState(30);
  const [reporte, setReporte] = useState(null);
  const [denegado, setDenegado] = useState(null);
  const [accesos, setAccesos] = useState([]);
  const [cargando, setCargando] = useState(false);

  const consultar = useCallback(async (refrescar = false) => {
    setCargando(true);
    try {
      const r = await api.get(`/reportes/${tipo}/?dias=${dias}${refrescar ? "&refrescar=1" : ""}`);
      setReporte(r);
      setDenegado(null);
      toast.fire({ icon: "info", title: r.desde_cache ? "Reporte obtenido desde caché" : "Reporte calculado" });
      setAccesos(await api.get("/reportes/accesos/"));
    } catch (e) {
      if (e.status === 403) {
        setDenegado(e.message);
        accesoDenegado(e.message);
      } else {
        error(e.message);
      }
    } finally {
      setCargando(false);
    }
  }, [tipo, dias]);

  useEffect(() => { consultar(); }, [consultar]);

  // Descarga en PDF o Excel: también pasa por el Proxy (permisos + auditoría)
  async function descargar(formato) {
    try {
      const nombre = await api.descargar(`/reportes/${tipo}/exportar/?dias=${dias}&formato=${formato}`);
      toast.fire({ icon: "success", title: `Descargado: ${nombre}` });
      setAccesos(await api.get("/reportes/accesos/"));
    } catch (e) {
      error(e.message, "No se pudo descargar");
    }
  }

  if (denegado) {
    return (
      <div className="card ts-tarjeta text-center p-5">
        <i className="bi bi-shield-lock fs-1 text-danger"></i>
        <h1 className="h4 mt-3">Acceso restringido</h1>
        <p className="text-muted mb-1">{denegado}</p>
        <small className="text-muted">El intento quedó registrado por el Proxy de reportes (auditoría).</small>
      </div>
    );
  }

  return (
    <>
      <div className="d-flex justify-content-between align-items-end mb-3">
        <h1 className="h3 mb-0">Reportes financieros</h1>
        <span className="badge text-bg-light border"><i className="bi bi-shield-check me-1"></i>Patrón Proxy</span>
      </div>

      <div className="card ts-tarjeta mb-3">
        <div className="card-body d-flex flex-wrap gap-2 align-items-end">
          <div>
            <label className="form-label small">Reporte</label>
            <select className="form-select" value={tipo} onChange={(e) => setTipo(e.target.value)}>
              <option value="ventas">Ventas</option>
              <option value="inventario">Inventario valorizado</option>
            </select>
          </div>
          {tipo === "ventas" && (
            <div>
              <label className="form-label small">Periodo</label>
              <select className="form-select" value={dias} onChange={(e) => setDias(Number(e.target.value))}>
                <option value={7}>Últimos 7 días</option><option value={30}>Últimos 30 días</option>
                <option value={90}>Últimos 90 días</option><option value={365}>Último año</option>
              </select>
            </div>
          )}
          <button className="btn btn-primary" onClick={() => consultar(false)} disabled={cargando}>
            <i className="bi bi-search me-1"></i>Consultar
          </button>
          <button className="btn btn-outline-secondary" onClick={() => consultar(true)} disabled={cargando}>
            <i className="bi bi-arrow-clockwise me-1"></i>Recalcular (ignorar caché)
          </button>
          {reporte && (
            <div className="btn-group">
              <button className="btn btn-outline-danger" onClick={() => descargar("pdf")} disabled={cargando}>
                <i className="bi bi-file-earmark-pdf me-1"></i>PDF
              </button>
              <button className="btn btn-outline-success" onClick={() => descargar("xlsx")} disabled={cargando}>
                <i className="bi bi-file-earmark-excel me-1"></i>Excel
              </button>
            </div>
          )}
          {reporte && (
            <span className={`badge ms-auto ${reporte.desde_cache ? "text-bg-info" : "text-bg-secondary"}`}>
              <i className={`bi ${reporte.desde_cache ? "bi-lightning-charge" : "bi-cpu"} me-1`}></i>
              {reporte.desde_cache ? "Desde caché" : "Calculado ahora"}
            </span>
          )}
        </div>
      </div>

      {reporte && tipo === "ventas" && "total_ventas" in reporte && (
        <>
          <div className="row g-3 mb-3">
            {[["Total vendido", soles(reporte.total_ventas), "bi-cash-stack", "success"],
              ["Pagos aprobados", reporte.cantidad_operaciones, "bi-check2-circle", "primary"],
              ["Pagos rechazados", reporte.rechazadas, "bi-x-octagon", "danger"]].map(([t, v, i, c]) => (
              <div className="col-md-4" key={t}>
                <div className="card ts-tarjeta"><div className="card-body d-flex gap-3 align-items-center">
                  <div className={`ts-icono bg-${c}-subtle text-${c}`}><i className={`bi ${i}`}></i></div>
                  <div><div className="small text-muted">{t}</div><div className="fs-4 fw-semibold">{v}</div></div>
                </div></div>
              </div>
            ))}
          </div>
          <div className="card ts-tarjeta mb-3"><div className="card-body">
            <h2 className="h6">{reporte.titulo} · por pasarela</h2>
            {reporte.por_pasarela.length === 0 ? <p className="text-muted mb-0">Aún no hay pagos aprobados en el periodo.</p> : (
              <>
              <div className="mb-4" style={{ maxWidth: 640 }}>
                <GraficoBarras formato={soles} datos={reporte.por_pasarela.map((f) => ({
                  etiqueta: f.pasarela, valor: Number(f.total), detalle: `${f.cantidad} pago(s) aprobados` }))} />
              </div>
              <table className="table mb-0">
                <thead><tr><th>Pasarela</th><th className="text-center">Operaciones</th><th className="text-end">Total</th></tr></thead>
                <tbody>{reporte.por_pasarela.map((f) => (
                  <tr key={f.pasarela}><td>{f.pasarela}</td><td className="text-center">{f.cantidad}</td><td className="text-end">{soles(f.total)}</td></tr>
                ))}</tbody>
              </table>
              </>
            )}
          </div></div>

          {reporte.por_responsable?.length > 0 && (
            <div className="card ts-tarjeta mb-3"><div className="card-body">
              <h2 className="h6"><i className="bi bi-person-badge me-1"></i>Ventas por responsable</h2>
              <div style={{ maxWidth: 640 }}>
                <GraficoBarras formato={soles} datos={reporte.por_responsable.map((f) => ({
                  etiqueta: f.responsable, valor: Number(f.total), detalle: `${f.ventas} venta(s) pagadas` }))} />
              </div>
            </div></div>
          )}

          <div className="card ts-tarjeta mb-3"><div className="card-body">
            <div className="d-flex justify-content-between align-items-center mb-2">
              <h2 className="h6 mb-0"><i className="bi bi-credit-card me-1"></i>Detalle de pagos del periodo</h2>
              <small className="text-muted">{reporte.pagos?.length || 0} movimiento(s)</small>
            </div>
            {!reporte.pagos?.length ? <p className="text-muted mb-0">No hay pagos en el periodo.</p> : (
              <div className="table-responsive" style={{ maxHeight: 420 }}>
                <table className="table table-sm small align-middle mb-0">
                  <thead className="sticky-top bg-white"><tr><th>Fecha</th><th>Pedido</th><th>Cliente</th><th>Responsable</th>
                    <th>Pasarela</th><th className="text-end">Monto</th><th>Estado</th><th>Referencia</th></tr></thead>
                  <tbody>{reporte.pagos.map((p, i) => (
                    <tr key={i} title={p.mensaje}>
                      <td className="text-nowrap">{fecha(p.fecha)}</td><td>{p.pedido}</td>
                      <td>{p.cliente}{p.cliente_dni && <div className="text-muted">DNI {p.cliente_dni}</div>}</td>
                      <td>{p.responsable}</td><td>{p.pasarela}</td>
                      <td className="text-end text-nowrap">{soles(p.monto)}</td>
                      <td><span className={`badge ${p.estado === "APROBADO" ? "text-bg-success" : "text-bg-danger"}`}>{p.estado}</span></td>
                      <td>{p.referencia || "—"}</td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            )}
          </div></div>
        </>
      )}

      {reporte && tipo === "inventario" && "valor_total" in reporte && (
        <div className="card ts-tarjeta mb-3"><div className="card-body">
          <h2 className="h6">{reporte.titulo}</h2>
          <p className="fs-3 fw-semibold mb-1">{soles(reporte.valor_total)}</p>
          <p className="text-muted">{reporte.total_productos} productos activos</p>
          <h3 className="h6">Productos bajo el mínimo</h3>
          <table className="table table-sm mb-0">
            <thead><tr><th>Código</th><th>Producto</th><th className="text-center">Stock</th><th className="text-center">Mínimo</th></tr></thead>
            <tbody>{reporte.productos_bajo_minimo.map((p) => (
              <tr key={p.codigo} className="table-warning"><td>{p.codigo}</td><td>{p.nombre}</td>
                <td className="text-center">{p.stock}</td><td className="text-center">{p.stock_minimo}</td></tr>
            ))}</tbody>
          </table>
        </div></div>
      )}

      <div className="card ts-tarjeta"><div className="card-body">
        <h2 className="h6"><i className="bi bi-journal-text me-1"></i>Auditoría de accesos (registrada por el Proxy)</h2>
        <table className="table table-sm small mb-0">
          <thead><tr><th>Fecha</th><th>Usuario</th><th>Reporte</th><th>Resultado</th><th>Origen</th></tr></thead>
          <tbody>{accesos.slice(0, 10).map((a, i) => (
            <tr key={i}>
              <td>{fecha(a.fecha)}</td><td>{a.usuario}</td><td>{a.tipo}</td>
              <td>{a.permitido ? <span className="text-success">Permitido</span> : <span className="text-danger">Denegado</span>}</td>
              <td>{a.permitido ? (a.desde_cache ? "Caché" : "Cálculo") : "—"}</td>
            </tr>
          ))}</tbody>
        </table>
      </div></div>
    </>
  );
}
