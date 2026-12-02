// Panel principal: resumen y gráficos según el rol del usuario.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import GraficoBarras from "../componentes/GraficoBarras";
import { useAuth } from "../context/AuthContext";
import { api } from "../servicios/api";
import { soles } from "../servicios/formato";

function Tarjeta({ icono, color, titulo, valor, enlace }) {
  return (
    <div className="col-sm-6 col-lg-4 col-xxl">
      <Link to={enlace} className="text-decoration-none text-reset">
        <div className="card ts-tarjeta h-100">
          <div className="card-body d-flex align-items-center gap-3">
            <div className={`ts-icono bg-${color}-subtle text-${color}`}><i className={`bi ${icono}`}></i></div>
            <div>
              <div className="text-muted small">{titulo}</div>
              <div className="fs-4 fw-semibold text-nowrap">{valor ?? <span className="placeholder col-4"></span>}</div>
            </div>
          </div>
        </div>
      </Link>
    </div>
  );
}

const ESTADOS = { CREADO: "Creados", PROCESADO: "Procesados", PAGADO: "Pagados", CANCELADO: "Cancelados" };

export default function Panel() {
  const { usuario } = useAuth();
  const p = usuario.permisos;
  const [datos, setDatos] = useState({});

  useEffect(() => {
    const consultas = {
      productos: api.get("/catalogo/productos/?tamano=1").then((r) => r.total_productos),
      pedidos: api.get("/pedidos/"),
      estrategia: api.get("/precios/configuracion/").then((r) => r.nombre),
    };
    if (p.recibe_alertas) {
      consultas.alertas = api.get("/inventario/notificaciones/?no_leidas=1").then((r) => r.length);
    }
    if (p.gestiona_inventario || p.recibe_alertas) {
      consultas.bajoMinimo = api.get("/inventario/productos/?bajo_minimo=1");
    }
    if (p.ver_reportes) {
      consultas.ventas = api.get("/reportes/ventas/?dias=30");
    }
    Promise.all(Object.entries(consultas).map(([k, promesa]) => promesa.then((v) => [k, v]).catch(() => [k, null])))
      .then((pares) => setDatos(Object.fromEntries(pares)));
  }, [p.recibe_alertas, p.gestiona_inventario, p.ver_reportes]);

  const pedidos = datos.pedidos || [];
  const porEstado = Object.entries(ESTADOS).map(([estado, etiqueta]) => {
    const lista = pedidos.filter((x) => x.estado === estado);
    const monto = lista.reduce((s, x) => s + Number(x.total), 0);
    return { etiqueta, valor: lista.length, detalle: `${lista.length} pedido(s) · ${soles(monto)}` };
  });
  const porPasarela = (datos.ventas?.por_pasarela || []).map((f) => ({
    etiqueta: f.pasarela, valor: Number(f.total), detalle: `${f.cantidad} pago(s) aprobados`,
  }));

  return (
    <>
      <div className="ts-hero p-4 mb-4 d-flex flex-wrap justify-content-between align-items-center gap-3">
        <div>
          <h1 className="h3 mb-1">Hola, {usuario.nombre} 👋</h1>
          <div className="opacity-75">Rol: {usuario.rol_nombre} · Política de precios: {datos.estrategia ?? "…"}</div>
        </div>
        <div className="d-flex gap-2 flex-wrap">
          <Link to="/catalogo" className="btn btn-light"><i className="bi bi-cart-plus me-1"></i>Nuevo pedido</Link>
          {p.ver_reportes && <Link to="/reportes" className="btn btn-outline-light"><i className="bi bi-graph-up me-1"></i>Reportes</Link>}
          {p.es_admin && <Link to="/configuracion" className="btn btn-outline-light"><i className="bi bi-gear me-1"></i>Configuración</Link>}
        </div>
      </div>

      <div className="row g-3 mb-4">
        <Tarjeta icono="bi-grid" color="primary" titulo="Productos en catálogo" valor={datos.productos} enlace="/catalogo" />
        <Tarjeta icono="bi-receipt" color="success" titulo={p.gestiona_pedidos ? "Pedidos registrados" : "Mis pedidos"}
                 valor={datos.pedidos?.length} enlace="/pedidos" />
        {"bajoMinimo" in datos && (
          <Tarjeta icono="bi-exclamation-triangle" color="warning" titulo="Productos bajo el mínimo"
                   valor={datos.bajoMinimo?.length} enlace="/inventario" />
        )}
        {"alertas" in datos && (
          <Tarjeta icono="bi-bell" color="danger" titulo="Alertas sin leer" valor={datos.alertas} enlace="/inventario" />
        )}
        {"ventas" in datos && datos.ventas && (
          <Tarjeta icono="bi-cash-stack" color="info" titulo="Ventas últimos 30 días"
                   valor={soles(datos.ventas.total_ventas)} enlace="/reportes" />
        )}
      </div>

      <div className="row g-3">
        <div className={p.ver_reportes ? "col-lg-6" : "col-lg-7"}>
          <div className="card ts-tarjeta h-100"><div className="card-body">
            <h2 className="h6 mb-1">Pedidos por estado</h2>
            <p className="small text-muted mb-3">Cantidad de pedidos en cada estado del ciclo de vida (patrón State).</p>
            <GraficoBarras datos={porEstado} ordenar={false} vacio="Aún no hay pedidos registrados" />
          </div></div>
        </div>

        {p.ver_reportes && (
          <div className="col-lg-6">
            <div className="card ts-tarjeta h-100"><div className="card-body">
              <h2 className="h6 mb-1">Ventas por pasarela · últimos 30 días</h2>
              <p className="small text-muted mb-3">Monto cobrado con cada adaptador de pago (patrón Adapter).</p>
              <GraficoBarras datos={porPasarela} formato={soles} vacio="Aún no hay pagos aprobados" />
            </div></div>
          </div>
        )}

        {datos.bajoMinimo && (
          <div className={p.ver_reportes ? "col-12" : "col-lg-5"}>
            <div className="card ts-tarjeta h-100"><div className="card-body">
              <div className="d-flex justify-content-between mb-2">
                <h2 className="h6 mb-0">Reponer pronto</h2>
                <Link to="/inventario" className="small">Ver inventario</Link>
              </div>
              {datos.bajoMinimo.length === 0 && <div className="ts-vacio"><i className="bi bi-check2-circle"></i>Todo el stock está sobre el mínimo</div>}
              <ul className="list-group list-group-flush">
                {datos.bajoMinimo.slice(0, 5).map((x) => (
                  <li key={x.id} className="list-group-item px-0 d-flex justify-content-between align-items-center">
                    <span><i className="bi bi-exclamation-triangle text-warning me-2"></i>{x.nombre}</span>
                    <span className="badge text-bg-light border">{x.stock} / mín. {x.stock_minimo}</span>
                  </li>
                ))}
              </ul>
            </div></div>
          </div>
        )}
      </div>
    </>
  );
}
