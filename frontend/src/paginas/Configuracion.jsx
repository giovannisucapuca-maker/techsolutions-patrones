// Configuración (solo Administrador):
// - Pasarelas de pago – patrón ADAPTER (RF2: habilitar / deshabilitar).
// - Política de precios – patrón STRATEGY (RF10: elegir estrategia).
import { useEffect, useState } from "react";

import { confirmar, error, exito, toast } from "../servicios/alertas";
import { api } from "../servicios/api";
import { fecha, soles } from "../servicios/formato";

const ICONOS_PASARELA = { PAYPAL: "bi-paypal", YAPE: "bi-phone", PLIN: "bi-phone-vibrate", MERCADOPAGO: "bi-credit-card-2-front" };

function Pasarelas() {
  const [pasarelas, setPasarelas] = useState([]);
  const [transacciones, setTransacciones] = useState([]);

  function cargar() {
    api.get("/pagos/pasarelas/").then(setPasarelas).catch((e) => error(e.message));
    api.get("/pagos/transacciones/").then(setTransacciones).catch(() => {});
  }
  useEffect(cargar, []);

  async function cambiar(p) {
    try {
      await api.patch(`/pagos/pasarelas/${p.codigo}/`, { habilitada: !p.habilitada });
      toast.fire({ icon: "success", title: `${p.nombre} ${p.habilitada ? "deshabilitada" : "habilitada"}` });
      cargar();
    } catch (e) {
      error(e.message);
    }
  }

  return (
    <div className="card ts-tarjeta mb-4"><div className="card-body">
      <div className="d-flex justify-content-between mb-3">
        <h2 className="h5 mb-0"><i className="bi bi-credit-card me-2"></i>Pasarelas de pago</h2>
        <span className="badge text-bg-light border">Patrón Adapter</span>
      </div>
      <div className="row g-3 mb-3">
        {pasarelas.map((p) => (
          <div className="col-md-6 col-xl-3" key={p.codigo}>
            <div className={`border rounded-3 p-3 d-flex justify-content-between align-items-center ${p.habilitada ? "border-success" : ""}`}>
              <div>
                <i className={`bi ${ICONOS_PASARELA[p.codigo] || "bi-wallet2"} fs-4 me-2`}></i>
                <span className="fw-semibold">{p.nombre}</span>
                <div className={`small ${p.habilitada ? "text-success" : "text-muted"}`}>{p.habilitada ? "Habilitada" : "Deshabilitada"}</div>
                {!p.configurada && (
                  <div className="small text-warning-emphasis" title="Agrega sus llaves en backend/.env y reinicia el servidor">
                    <i className="bi bi-exclamation-triangle me-1"></i>Falta configurar llaves
                  </div>
                )}
              </div>
              <div className="form-check form-switch fs-4 mb-0">
                <input className="form-check-input" type="checkbox" checked={p.habilitada} onChange={() => cambiar(p)} />
              </div>
            </div>
          </div>
        ))}
      </div>
      <h3 className="h6">Últimas transacciones</h3>
      <table className="table table-sm small mb-0">
        <thead><tr><th>Fecha</th><th>Pedido</th><th>Pasarela</th><th className="text-end">Monto</th><th>Estado</th><th>Referencia</th></tr></thead>
        <tbody>{transacciones.slice(0, 8).map((t) => (
          <tr key={t.id}><td>{fecha(t.fecha)}</td><td>{t.pedido_id}</td><td>{t.pasarela}</td><td className="text-end">{soles(t.monto)}</td>
            <td className={t.estado === "APROBADO" ? "text-success" : "text-danger"}>{t.estado}</td><td>{t.referencia || "—"}</td></tr>
        ))}</tbody>
      </table>
    </div></div>
  );
}

function Precios() {
  const [config, setConfig] = useState(null);
  const [form, setForm] = useState({});
  const [productos, setProductos] = useState([]);
  const [productoId, setProductoId] = useState("");
  const [simulacion, setSimulacion] = useState(null);

  useEffect(() => {
    api.get("/precios/configuracion/").then((c) => { setConfig(c); setForm(c); }).catch((e) => error(e.message));
    api.get("/catalogo/productos/?tamano=50").then((r) => {
      setProductos(r.productos);
      if (r.productos.length) setProductoId(String(r.productos[0].id));
    });
  }, []);

  useEffect(() => {
    if (productoId) api.get(`/precios/simular/${productoId}/`).then(setSimulacion).catch(() => {});
  }, [productoId, config]);

  async function guardar() {
    const nombre = config.disponibles.find((d) => d.codigo === form.estrategia)?.nombre;
    if (!(await confirmar(`Todos los pedidos nuevos usarán: ${nombre}.`, "¿Cambiar la política de precios?", "Sí, aplicar"))) return;
    try {
      const nueva = await api.put("/precios/configuracion/", {
        estrategia: form.estrategia, porcentaje_descuento: form.porcentaje_descuento,
        recargo_demanda: form.recargo_demanda, recargo_temporada: form.recargo_temporada,
        meses_temporada_alta: form.meses_temporada_alta,
      });
      setConfig(nueva);
      setForm(nueva);
      exito(`Estrategia vigente: ${nueva.nombre}`, "Política actualizada");
    } catch (e) {
      error(e.message);
    }
  }

  if (!config) return null;
  const campo = (nombre, etiqueta, tipo = "number") => (
    <div className="col-md-4">
      <label className="form-label small">{etiqueta}</label>
      <input type={tipo} className="form-control" value={form[nombre] ?? ""}
             onChange={(e) => setForm({ ...form, [nombre]: e.target.value })} />
    </div>
  );

  return (
    <div className="card ts-tarjeta"><div className="card-body">
      <div className="d-flex justify-content-between mb-3">
        <h2 className="h5 mb-0"><i className="bi bi-tags me-2"></i>Política de precios</h2>
        <span className="badge text-bg-light border">Patrón Strategy</span>
      </div>

      <div className="row g-3 mb-3">
        {config.disponibles.map((d) => (
          <div className="col-md-4" key={d.codigo}>
            <label className={`border rounded-3 p-3 w-100 h-100 ${form.estrategia === d.codigo ? "border-primary bg-primary-subtle" : ""}`}
                   style={{ cursor: "pointer" }}>
              <input type="radio" className="form-check-input me-2" checked={form.estrategia === d.codigo}
                     onChange={() => setForm({ ...form, estrategia: d.codigo })} />
              <span className="fw-semibold">{d.nombre}</span>
              {config.estrategia === d.codigo && <span className="badge text-bg-success ms-2">Vigente</span>}
            </label>
          </div>
        ))}
      </div>

      <div className="row g-3 mb-3">
        {form.estrategia === "DESCUENTO" && campo("porcentaje_descuento", "Descuento (%)")}
        {form.estrategia === "DINAMICO" && (
          <>
            {campo("recargo_demanda", "Recargo por demanda alta (%)")}
            {campo("recargo_temporada", "Recargo por temporada alta (%)")}
            {campo("meses_temporada_alta", "Meses de temporada alta (ej. 7,12)", "text")}
          </>
        )}
      </div>
      <button className="btn btn-primary mb-4" onClick={guardar}><i className="bi bi-save me-1"></i>Guardar política</button>

      <h3 className="h6">Simulador: compara las estrategias</h3>
      <select className="form-select mb-2" style={{ maxWidth: 400 }} value={productoId} onChange={(e) => setProductoId(e.target.value)}>
        {productos.map((p) => <option key={p.id} value={p.id}>{p.nombre} — base {soles(p.precio_base)}</option>)}
      </select>
      {simulacion && (
        <table className="table table-sm mb-0">
          <thead><tr><th>Estrategia</th><th>Detalle</th><th className="text-end">Precio</th></tr></thead>
          <tbody>{simulacion.estrategias.map((s) => (
            <tr key={s.estrategia} className={s.estrategia === simulacion.vigente ? "table-success fw-semibold" : ""}>
              <td>{s.nombre}</td><td className="small text-muted">{s.detalle}</td><td className="text-end">{soles(s.precio)}</td>
            </tr>
          ))}</tbody>
        </table>
      )}
    </div></div>
  );
}

export default function Configuracion() {
  return (
    <>
      <h1 className="h3 mb-3">Configuración del sistema</h1>
      <Pasarelas />
      <Precios />
    </>
  );
}
