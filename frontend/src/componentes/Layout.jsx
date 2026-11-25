// Estructura común: barra lateral con el menú según el rol + contenido.
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import { confirmar } from "../servicios/alertas";

// Cada opción indica qué permiso necesita (null = todos los usuarios).
const MENU = [
  { ruta: "/", icono: "bi-speedometer2", texto: "Panel", permiso: null },
  { ruta: "/catalogo", icono: "bi-grid", texto: "Catálogo", permiso: null },
  { ruta: "/pedidos", icono: "bi-receipt", texto: "Pedidos", permiso: null },
  { ruta: "/inventario", icono: "bi-box-seam", texto: "Inventario", permiso: "inventario_o_alertas" },
  { ruta: "/reportes", icono: "bi-graph-up", texto: "Reportes", permiso: null },
  { ruta: "/configuracion", icono: "bi-gear", texto: "Configuración", permiso: "es_admin" },
];

function puedeVer(opcion, permisos) {
  if (!opcion.permiso) return true;
  if (opcion.permiso === "inventario_o_alertas") return permisos.gestiona_inventario || permisos.recibe_alertas;
  return permisos[opcion.permiso];
}

export default function Layout() {
  const { usuario, logout } = useAuth();
  const navigate = useNavigate();

  async function salir() {
    if (await confirmar("Se cerrará tu sesión actual.", "¿Cerrar sesión?", "Sí, salir")) {
      await logout();
      navigate("/login");
    }
  }

  return (
    <div className="d-flex">
      <aside className="ts-sidebar d-flex flex-column p-3 text-white">
        <div className="ts-marca fs-5 mb-4"><i className="bi bi-building-gear me-2"></i>TechSolutions</div>
        <nav className="nav flex-column gap-1 flex-grow-1">
          {MENU.filter((o) => puedeVer(o, usuario.permisos)).map((o) => (
            <NavLink key={o.ruta} to={o.ruta} end={o.ruta === "/"} className="nav-link">
              <i className={`bi ${o.icono} me-2`}></i>{o.texto}
            </NavLink>
          ))}
        </nav>
        <div className="border-top border-secondary pt-3">
          <div className="small">{usuario.nombre}</div>
          <span className="badge bg-light text-dark mb-2">{usuario.rol_nombre}</span>
          <button className="btn btn-outline-light btn-sm w-100" onClick={salir}>
            <i className="bi bi-box-arrow-right me-1"></i>Cerrar sesión
          </button>
        </div>
      </aside>

      <main className="flex-grow-1 p-4">
        <Outlet />
      </main>
    </div>
  );
}