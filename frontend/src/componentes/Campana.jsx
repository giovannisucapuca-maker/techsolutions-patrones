// Campana de notificaciones (Observer en la interfaz).
// Consulta cada 30 segundos las alertas de stock sin leer del usuario.
import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../servicios/api";
import { fecha } from "../servicios/formato";

export default function Campana() {
  const [alertas, setAlertas] = useState([]);
  const [abierta, setAbierta] = useState(false);
  const caja = useRef(null);

  const cargar = useCallback(() => {
    api.get("/inventario/notificaciones/?no_leidas=1").then(setAlertas).catch(() => {});
  }, []);

  useEffect(() => {
    cargar();
    const intervalo = setInterval(cargar, 30000);
    return () => clearInterval(intervalo);
  }, [cargar]);

  // Cierra el menú al hacer clic fuera
  useEffect(() => {
    const cerrar = (e) => { if (caja.current && !caja.current.contains(e.target)) setAbierta(false); };
    document.addEventListener("mousedown", cerrar);
    return () => document.removeEventListener("mousedown", cerrar);
  }, []);

  async function marcarLeida(id) {
    await api.post(`/inventario/notificaciones/${id}/leer/`);
    cargar();
  }

  return (
    <div className="position-relative" ref={caja}>
      <button className="btn btn-light position-relative" onClick={() => { setAbierta((a) => !a); cargar(); }}
              aria-label={`Alertas de stock: ${alertas.length} sin leer`}>
        <i className={`bi ${alertas.length ? "bi-bell-fill" : "bi-bell"}`}></i>
        {alertas.length > 0 && (
          <span className="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger">
            {alertas.length}
          </span>
        )}
      </button>
      {abierta && (
        <div className="ts-desplegable shadow">
          <div className="d-flex justify-content-between align-items-center px-3 py-2 border-bottom">
            <b className="small">Alertas de stock</b>
            <Link to="/inventario" className="small" onClick={() => setAbierta(false)}>Ver todas</Link>
          </div>
          {alertas.length === 0 && <div className="p-3 small text-muted">No tienes alertas pendientes 🎉</div>}
          {alertas.slice(0, 6).map((a) => (
            <div key={a.id} className="px-3 py-2 border-bottom small d-flex gap-2">
              <i className="bi bi-exclamation-triangle-fill text-warning mt-1"></i>
              <div className="flex-grow-1">
                <div>{a.mensaje}</div>
                <div className="text-muted">{fecha(a.fecha)}</div>
              </div>
              <button className="btn btn-sm btn-link p-0" title="Marcar como leída" onClick={() => marcarLeida(a.id)}>
                <i className="bi bi-check2"></i>
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
