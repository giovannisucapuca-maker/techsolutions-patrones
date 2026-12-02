// Catálogo de productos – patrón ITERATOR (RF11, RF12).
// La pantalla solo pide "la página N con estos filtros"; nunca recibe
// ni conoce la colección completa. Navega con Anterior / Siguiente.
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import SelectorCliente from "../componentes/SelectorCliente";
import { useAuth } from "../context/AuthContext";
import { confirmar, error, exito, toast } from "../servicios/alertas";
import { api } from "../servicios/api";
import { soles } from "../servicios/formato";
import { pedirDatosPago } from "../servicios/pago";

const FILTROS_INICIALES = { q: "", categoria: "", orden: "nombre", disponibles: false, precio_min: "", precio_max: "" };

export default function Catalogo() {
  const navigate = useNavigate();
  const { usuario } = useAuth();
  const [filtros, setFiltros] = useState(FILTROS_INICIALES);
  const [busqueda, setBusqueda] = useState("");
  const [pagina, setPagina] = useState(1);
  const [datos, setDatos] = useState(null);
  const [categorias, setCategorias] = useState([]);
  const [carrito, setCarrito] = useState({});   // { productoId: { producto, cantidad } }
  const [cliente, setCliente] = useState(null);   // a quién se le vende (solo personal de ventas)
  const vende = usuario.permisos.gestiona_pedidos;

  useEffect(() => {
    api.get("/catalogo/categorias/").then(setCategorias).catch(() => {});
  }, []);

  useEffect(() => {
    const p = new URLSearchParams({ pagina, tamano: 6, orden: filtros.orden });
    if (filtros.q) p.set("q", filtros.q);
    if (filtros.categoria) p.set("categoria", filtros.categoria);
    if (filtros.disponibles) p.set("disponibles", "1");
    if (filtros.precio_min) p.set("precio_min", filtros.precio_min);
    if (filtros.precio_max) p.set("precio_max", filtros.precio_max);
    api.get(`/catalogo/productos/?${p}`).then(setDatos).catch((e) => error(e.message));
  }, [filtros, pagina]);

  function cambiarFiltro(campo, valor) {
    setFiltros((f) => ({ ...f, [campo]: valor }));
    setPagina(1);
  }

  function agregar(producto) {
    setCarrito((c) => {
      const actual = c[producto.id]?.cantidad || 0;
      if (actual >= producto.stock) {
        toast.fire({ icon: "warning", title: `Solo hay ${producto.stock} unidades` });
        return c;
      }
      toast.fire({ icon: "success", title: `${producto.nombre} agregado` });
      return { ...c, [producto.id]: { producto, cantidad: actual + 1 } };
    });
  }

  function cambiarCantidad(id, delta) {
    setCarrito((c) => {
      const item = c[id];
      const cantidad = item.cantidad + delta;
      if (cantidad <= 0) {
        const { [id]: _, ...resto } = c;
        return resto;
      }
      if (cantidad > item.producto.stock) return c;
      return { ...c, [id]: { ...item, cantidad } };
    });
  }

  const items = Object.values(carrito);
  const totalCarrito = items.reduce((s, i) => s + Number(i.producto.precio_final) * i.cantidad, 0);

  // Cobrar en el momento: Confirmar + Pagar (checkout) con el diálogo de pasarelas
  async function cobrar(pedido) {
    const datos = await pedirDatosPago(pedido.total);
    if (!datos) return;
    try {
      const r = await api.post(`/pedidos/${pedido.id}/checkout/`, datos);
      await exito(`Boleta ${r.pago.comprobante} · Referencia ${r.pago.referencia}`, "¡Pago aprobado!");
    } catch (e) {
      await error(`${e.message}. Puedes reintentar el pago desde "Pedidos".`, "Pago rechazado");
    }
  }

  async function crearPedido() {
    if (vende && !cliente) return error("Primero busca y selecciona al cliente (por DNI o nombre).", "Falta el cliente");
    const para = vende ? ` para ${cliente.nombre}` : "";
    if (!(await confirmar(`Se creará un pedido${para} con ${items.length} producto(s) por ${soles(totalCarrito)}.`,
                          "¿Crear pedido?", "Sí, crear"))) return;
    try {
      const pedido = await api.post("/pedidos/", {
        ...(vende ? { cliente_id: cliente.id } : {}),
        items: items.map((i) => ({ producto_id: i.producto.id, cantidad: i.cantidad })),
      });
      setCarrito({});
      setCliente(null);
      const pregunta = vende
        ? `Pedido ${pedido.codigo} de ${pedido.cliente} por ${soles(pedido.total)}. ¿Cobrar ahora?`
        : `Tu pedido ${pedido.codigo} fue creado por ${soles(pedido.total)}. ¿Deseas pagarlo ahora?`;
      if (await confirmar(pregunta, "¡Pedido creado!", vende ? "Sí, cobrar ahora" : "Sí, pagar ahora")) {
        await cobrar(pedido);
      }
      navigate("/pedidos", { state: { abrir: pedido.id } });
    } catch (e) {
      error(e.message);
    }
  }

  return (
    <>
      <div className="d-flex justify-content-between align-items-end mb-3">
        <div>
          <h1 className="h3 mb-0">Catálogo de productos</h1>
          <small className="text-muted">Precios con: <b>{datos?.estrategia_precio}</b></small>
        </div>
        <span className="badge text-bg-light border"><i className="bi bi-arrow-repeat me-1"></i>Patrón Iterator</span>
      </div>

      {/* ---------- Filtros ---------- */}
      <div className="card ts-tarjeta mb-3">
        <div className="card-body row g-2 align-items-end">
          <form className="col-md-4" onSubmit={(e) => { e.preventDefault(); cambiarFiltro("q", busqueda.trim()); }}>
            <label className="form-label small">Buscar</label>
            <div className="input-group">
              <input className="form-control" placeholder="Nombre o código" value={busqueda}
                     onChange={(e) => setBusqueda(e.target.value)} />
              <button className="btn btn-primary"><i className="bi bi-search"></i></button>
            </div>
          </form>
          <div className="col-md-2">
            <label className="form-label small">Categoría</label>
            <select className="form-select" value={filtros.categoria}
                    onChange={(e) => cambiarFiltro("categoria", e.target.value)}>
              <option value="">Todas</option>
              {categorias.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}
            </select>
          </div>
          <div className="col-md-2">
            <label className="form-label small">Ordenar por</label>
            <select className="form-select" value={filtros.orden} onChange={(e) => cambiarFiltro("orden", e.target.value)}>
              <option value="nombre">Nombre</option>
              <option value="precio">Menor precio</option>
              <option value="-precio">Mayor precio</option>
              <option value="stock">Mayor stock</option>
            </select>
          </div>
          <div className="col-md-2">
            <label className="form-label small">Precio (S/)</label>
            <div className="input-group">
              <input type="number" className="form-control" placeholder="Mín" value={filtros.precio_min}
                     onChange={(e) => cambiarFiltro("precio_min", e.target.value)} />
              <input type="number" className="form-control" placeholder="Máx" value={filtros.precio_max}
                     onChange={(e) => cambiarFiltro("precio_max", e.target.value)} />
            </div>
          </div>
          <div className="col-md-2">
            <div className="form-check form-switch mb-2">
              <input id="disp" type="checkbox" className="form-check-input" checked={filtros.disponibles}
                     onChange={(e) => cambiarFiltro("disponibles", e.target.checked)} />
              <label htmlFor="disp" className="form-check-label small">Solo disponibles</label>
            </div>
            <button className="btn btn-outline-secondary btn-sm w-100"
                    onClick={() => { setFiltros(FILTROS_INICIALES); setBusqueda(""); setPagina(1); }}>
              Limpiar filtros
            </button>
          </div>
        </div>
      </div>

      <div className="row g-3">
        {/* ---------- Productos ---------- */}
        <div className="col-lg-8">
          {datos && datos.productos.length === 0 && (
            <div className="alert alert-light border text-center py-5">
              <i className="bi bi-inbox fs-1 d-block mb-2"></i>No se encontraron productos con esos filtros.
            </div>
          )}
          <div className="row g-3">
            {datos?.productos.map((p) => (
              <div className="col-md-6 col-xl-4" key={p.id}>
                <div className="card ts-tarjeta h-100">
                  <div className="card-body d-flex flex-column">
                    <div className="d-flex justify-content-between mb-1">
                      <span className="badge text-bg-light border">{p.categoria}</span>
                      <small className="text-muted">{p.codigo}</small>
                    </div>
                    <h2 className="h6 flex-grow-1">{p.nombre}</h2>
                    <div className="mb-2">
                      <span className="fs-5 fw-semibold">{soles(p.precio_final)}</span>
                      {p.precio_final !== p.precio_base && (
                        <small className="text-muted text-decoration-line-through ms-2">{soles(p.precio_base)}</small>
                      )}
                    </div>
                    <div className="d-flex justify-content-between align-items-center">
                      <span className={`small ${p.disponible ? "text-success" : "text-danger"}`}>
                        <i className="bi bi-box me-1"></i>{p.disponible ? `${p.stock} en stock` : "Agotado"}
                      </span>
                      <button className="btn btn-primary btn-sm" disabled={!p.disponible} onClick={() => agregar(p)}>
                        <i className="bi bi-cart-plus"></i> Agregar
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* ---------- Navegación del iterador ---------- */}
          {datos && datos.total_productos > 0 && (
            <div className="d-flex justify-content-between align-items-center mt-3">
              <button className="btn btn-outline-primary" disabled={!datos.tiene_anterior}
                      onClick={() => setPagina((n) => n - 1)}>
                <i className="bi bi-chevron-left"></i> Anterior
              </button>
              <span className="text-muted">
                Página <b>{datos.pagina}</b> de <b>{datos.total_paginas}</b> · {datos.total_productos} productos
              </span>
              <button className="btn btn-outline-primary" disabled={!datos.tiene_siguiente}
                      onClick={() => setPagina((n) => n + 1)}>
                Siguiente <i className="bi bi-chevron-right"></i>
              </button>
            </div>
          )}
        </div>

        {/* ---------- Carrito ---------- */}
        <div className="col-lg-4">
          <div className="card ts-tarjeta sticky-top" style={{ top: 16 }}>
            <div className="card-body">
              <h2 className="h6"><i className="bi bi-cart3 me-1"></i>{vende ? "Nueva venta" : "Nuevo pedido"}</h2>
              {vende && <SelectorCliente cliente={cliente} onCambiar={setCliente} />}
              {items.length === 0 && <p className="text-muted small mb-0">Agrega productos desde el catálogo.</p>}
              {items.map(({ producto, cantidad }) => (
                <div key={producto.id} className="d-flex justify-content-between align-items-center border-bottom py-2">
                  <div className="small">
                    <div>{producto.nombre}</div>
                    <div className="text-muted">{soles(producto.precio_final)} c/u</div>
                  </div>
                  <div className="btn-group btn-group-sm">
                    <button className="btn btn-outline-secondary" onClick={() => cambiarCantidad(producto.id, -1)}>−</button>
                    <span className="btn btn-light disabled">{cantidad}</span>
                    <button className="btn btn-outline-secondary" onClick={() => cambiarCantidad(producto.id, 1)}>+</button>
                  </div>
                </div>
              ))}
              {items.length > 0 && (
                <>
                  <div className="d-flex justify-content-between fw-semibold mt-3">
                    <span>Total</span><span>{soles(totalCarrito)}</span>
                  </div>
                  <button className="btn btn-success w-100 mt-3" onClick={crearPedido} disabled={vende && !cliente}>
                    <i className="bi bi-check2-circle me-1"></i>{vende ? "Registrar venta" : "Crear pedido"}
                  </button>
                  {vende && !cliente && <div className="small text-muted text-center mt-1">Selecciona el cliente para continuar.</div>}
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
