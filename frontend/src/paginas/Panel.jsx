// Panel principal: resumen según el rol del usuario.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import { api } from "../servicios/api";

function Tarjeta({ icono, color, titulo, valor, enlace }) {
  return (
    <div className="col-sm-6 col-xl-3">
      <Link to={enlace} className="text-decoration-none text-reset">
        <div className="card ts-tarjeta h-100">
          <div className="card-body d-flex align-items-center gap-3">
            <div className={`ts-icono bg-${color}-subtle text-${color}`}><i className={`bi ${icono}`}></i></div>
            <div>
              <div className="text-muted small">{titulo}</div>
              <div className="fs-4 fw-semibold">{valor ?? "—"}</div>
            </div>
          </div>
        </div>
      </Link>
    </div>
  );
}

export default function Panel() {
  const { usuario } = useAuth();
  const p = usuario.permisos;
  const [datos, setDatos] = useState({});

  useEffect(() => {
    const consultas = {
      productos: api.get("/catalogo/productos/?tamano=1").then((r) => r.total_productos),
      pedidos: api.get("/pedidos/").then((r) => r.length),
      estrategia: api.get("/precios/configuracion/").then((r) => r.nombre),
    };
    if (p.recibe_alertas) {
      consultas.alertas = api.get("/inventario/notificaciones/?no_leidas=1").then((r) => r.length);
    }
    if (p.gestiona_inventario || p.recibe_alertas) {
      consultas.bajoMinimo = api.get("/inventario/productos/?bajo_minimo=1").then((r) => r.length);
    }
    Promise.all(Object.entries(consultas).map(([k, promesa]) => promesa.then((v) => [k, v]).catch(() => [k, null])))
      .then((pares) => setDatos(Object.fromEntries(pares)));
  }, [p.recibe_alertas, p.gestiona_inventario]);

  return (
    <>
      <h1 className="h3 mb-1">Hola, {usuario.nombre} 👋</h1>
      <p className="text-muted mb-4">Rol: {usuario.rol_nombre}</p>

      <div className="row g-3 mb-4">
        <Tarjeta icono="bi-grid" color="primary" titulo="Productos en catálogo" valor={datos.productos} enlace="/catalogo" />
        <Tarjeta icono="bi-receipt" color="success" titulo={p.gestiona_pedidos ? "Pedidos registrados" : "Mis pedidos"}
                 valor={datos.pedidos} enlace="/pedidos" />
        {"bajoMinimo" in datos && (
          <Tarjeta icono="bi-exclamation-triangle" color="warning" titulo="Productos bajo el mínimo"
                   valor={datos.bajoMinimo} enlace="/inventario" />
        )}
        {"alertas" in datos && (
          <Tarjeta icono="bi-bell" color="danger" titulo="Alertas sin leer" valor={datos.alertas} enlace="/inventario" />
        )}
      </div>

      <div className="card ts-tarjeta">
        <div className="card-body">
          <h2 className="h6 text-muted mb-2"><i className="bi bi-tag me-1"></i>Política de precios vigente</h2>
          <p className="mb-0 fs-5">{datos.estrategia ?? "—"}</p>
        </div>
      </div>
    </>
  );
}