// Inventario y alertas – patrón OBSERVER (RF5, RF6).
// Cuando un movimiento deja el stock por debajo del mínimo, el sujeto
// notifica a sus observadores y aparece una alerta para Gerente y Compras.
import { useCallback, useEffect, useState } from "react";
import Swal from "sweetalert2";

import { useAuth } from "../context/AuthContext";
import { error, toast } from "../servicios/alertas";
import { api } from "../servicios/api";
import { fecha } from "../servicios/formato";

async function pedirNumero(titulo, etiqueta, valorInicial = "") {
  const { value } = await Swal.fire({
    title: titulo, input: "number", inputLabel: etiqueta, inputValue: valorInicial,
    inputAttributes: { min: 0, step: 1 }, showCancelButton: true,
    confirmButtonText: "Guardar", cancelButtonText: "Cancelar", confirmButtonColor: "#1d3557",
    inputValidator: (v) => (v === "" || Number(v) < 0 || !Number.isInteger(Number(v))) && "Ingresa un número entero válido",
  });
  return value === undefined ? null : Number(value);
}

export default function Inventario() {
  const { usuario } = useAuth();
  const { gestiona_inventario: gestiona, recibe_alertas: recibeAlertas } = usuario.permisos;
  const [pestana, setPestana] = useState("stock");
  const [soloBajo, setSoloBajo] = useState(false);
  const [productos, setProductos] = useState([]);
  const [alertas, setAlertas] = useState([]);

  const cargar = useCallback(async () => {
    try {
      setProductos(await api.get(`/inventario/productos/${soloBajo ? "?bajo_minimo=1" : ""}`));
      if (recibeAlertas) setAlertas(await api.get("/inventario/notificaciones/"));
    } catch (e) {
      error(e.message);
    }
  }, [soloBajo, recibeAlertas]);

  useEffect(() => { cargar(); }, [cargar]);

  async function configurarMinimo(p) {
    const minimo = await pedirNumero(`Stock mínimo de ${p.nombre}`, "Nuevo mínimo (RF6)", p.stock_minimo);
    if (minimo === null) return;
    try {
      const r = await api.patch(`/inventario/productos/${p.id}/minimo/`, { stock_minimo: minimo });
      toast.fire({ icon: r.bajo_minimo ? "warning" : "success",
                   title: r.bajo_minimo ? "Mínimo actualizado: producto bajo el mínimo" : "Mínimo actualizado" });
      cargar();
    } catch (e) {
      error(e.message);
    }
  }

  async function movimiento(p, tipo) {
    const cantidad = await pedirNumero(`${tipo === "ENTRADA" ? "Entrada" : "Salida"} de ${p.nombre}`,
                                       `Cantidad (stock actual: ${p.stock})`);
    if (!cantidad) return;
    try {
      const r = await api.post(`/inventario/productos/${p.id}/movimiento/`, { tipo, cantidad });
      toast.fire({ icon: r.bajo_minimo ? "warning" : "success",
                   title: r.bajo_minimo ? `Stock bajo: ${r.stock} unidades (alerta enviada)` : `Nuevo stock: ${r.stock}` });
      cargar();
    } catch (e) {
      error(e.message);
    }
  }

  async function marcarLeida(id) {
    await api.post(`/inventario/notificaciones/${id}/leer/`);
    cargar();
  }

  async function marcarTodas() {
    await Promise.all(alertas.filter((a) => !a.leida).map((a) => api.post(`/inventario/notificaciones/${a.id}/leer/`)));
    toast.fire({ icon: "success", title: "Alertas marcadas como leídas" });
    cargar();
  }

  const noLeidas = alertas.filter((a) => !a.leida).length;

  return (
    <>
      <div className="d-flex justify-content-between align-items-end mb-3">
        <h1 className="h3 mb-0">Inventario</h1>
        <span className="badge text-bg-light border"><i className="bi bi-broadcast me-1"></i>Patrón Observer</span>
      </div>

      <ul className="nav nav-tabs mb-3">
        <li className="nav-item">
          <button className={`nav-link ${pestana === "stock" ? "active" : ""}`} onClick={() => setPestana("stock")}>
            <i className="bi bi-box-seam me-1"></i>Stock
          </button>
        </li>
        {recibeAlertas && (
          <li className="nav-item">
            <button className={`nav-link ${pestana === "alertas" ? "active" : ""}`} onClick={() => setPestana("alertas")}>
              <i className="bi bi-bell me-1"></i>Alertas {noLeidas > 0 && <span className="badge text-bg-danger">{noLeidas}</span>}
            </button>
          </li>
        )}
      </ul>

      {pestana === "stock" && (
        <div className="card ts-tarjeta">
          <div className="card-body">
            <div className="form-check form-switch mb-3">
              <input id="bajo" type="checkbox" className="form-check-input" checked={soloBajo}
                     onChange={(e) => setSoloBajo(e.target.checked)} />
              <label htmlFor="bajo" className="form-check-label">Mostrar solo productos bajo el mínimo</label>
            </div>
            <div className="table-responsive">
              <table className="table align-middle">
                <thead><tr><th>Código</th><th>Producto</th><th>Categoría</th><th className="text-center">Stock</th>
                  <th className="text-center">Mínimo</th><th>Estado</th>{gestiona && <th className="text-end">Acciones</th>}</tr></thead>
                <tbody>
                  {productos.map((p) => (
                    <tr key={p.id} className={p.bajo_minimo ? "table-warning" : ""}>
                      <td>{p.codigo}</td><td>{p.nombre}</td><td>{p.categoria}</td>
                      <td className="text-center fw-semibold">{p.stock}</td>
                      <td className="text-center">{p.stock_minimo}</td>
                      <td>{p.bajo_minimo
                        ? <span className="badge text-bg-warning"><i className="bi bi-exclamation-triangle me-1"></i>Bajo mínimo</span>
                        : <span className="badge text-bg-success">OK</span>}</td>
                      {gestiona && (
                        <td className="text-end">
                          <div className="btn-group btn-group-sm">
                            <button className="btn btn-outline-success" title="Registrar entrada" onClick={() => movimiento(p, "ENTRADA")}>
                              <i className="bi bi-plus-lg"></i></button>
                            <button className="btn btn-outline-danger" title="Registrar salida" onClick={() => movimiento(p, "SALIDA")}>
                              <i className="bi bi-dash-lg"></i></button>
                            <button className="btn btn-outline-primary" title="Configurar mínimo" onClick={() => configurarMinimo(p)}>
                              <i className="bi bi-sliders"></i></button>
                          </div>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {pestana === "alertas" && (
        <div className="card ts-tarjeta">
          <div className="card-body">
            <div className="d-flex justify-content-between mb-3">
              <span className="text-muted">Notificaciones generadas automáticamente por el observador de stock.</span>
              {noLeidas > 0 && <button className="btn btn-sm btn-outline-primary" onClick={marcarTodas}>Marcar todas como leídas</button>}
            </div>
            {alertas.length === 0 && <p className="text-muted">No tienes alertas.</p>}
            <ul className="list-group">
              {alertas.map((a) => (
                <li key={a.id} className={`list-group-item d-flex justify-content-between align-items-center ${a.leida ? "" : "list-group-item-warning"}`}>
                  <div>
                    <i className={`bi ${a.leida ? "bi-bell" : "bi-bell-fill text-danger"} me-2`}></i>{a.mensaje}
                    <div className="small text-muted">{fecha(a.fecha)}</div>
                  </div>
                  {!a.leida && <button className="btn btn-sm btn-light" onClick={() => marcarLeida(a.id)}>Marcar leída</button>}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </>
  );
}
