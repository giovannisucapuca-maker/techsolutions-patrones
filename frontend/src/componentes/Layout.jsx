// Estructura común: barra lateral (menú según el rol) + barra superior + contenido.
// En pantallas pequeñas la barra lateral se oculta y se abre con el botón ☰.
import { useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import { confirmar } from "../servicios/alertas";
import Campana from "./Campana";
import Logo from "./Logo";

// Cada opción indica qué permiso necesita (null = todos los usuarios).
const MENU = [
  { ruta: "/", icono: "bi-speedometer2", texto: "Panel", permiso: null },
  { ruta: "/catalogo", icono: "bi-grid", texto: "Catálogo", permiso: null },
  { ruta: "/pedidos", icono: "bi-receipt", texto: "Pedidos", permiso: null },
  { ruta: "/inventario", icono: "bi-box-seam", texto: "Inventario", permiso: "inventario_o_alertas" },
  { ruta: "/reportes", icono: "bi-graph-up", texto: "Reportes", permiso: null },
  { ruta: "/perfil", icono: "bi-person-circle", texto: "Mi perfil", permiso: null },
  { ruta: "/usuarios", icono: "bi-people", texto: "Usuarios", permiso: "es_admin" },
  { ruta: "/configuracion", icono: "bi-gear", texto: "Configuración", permiso: "es_admin" },
];

function puedeVer(opcion, permisos) {
  if (!opcion.permiso) return true;
  if (opcion.permiso === "inventario_o_alertas") return permisos.gestiona_inventario || permisos.recibe_alertas;
  return permisos[opcion.permiso];
}

function iniciales(nombre) {
  return nombre.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();
}

export default function Layout() {
  const { usuario, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [menuAbierto, setMenuAbierto] = useState(false);
  const opciones = MENU.filter((o) => puedeVer(o, usuario.permisos));
  const actual = opciones.find((o) => (o.ruta === "/" ? pathname === "/" : pathname.startsWith(o.ruta)));

  async function salir() {
    if (await confirmar("Se cerrará tu sesión actual.", "¿Cerrar sesión?", "Sí, salir")) {
      await logout();
      navigate("/login");
    }
  }

  return (
    <div className="d-flex">
      {menuAbierto && <div className="ts-fondo-menu d-lg-none" onClick={() => setMenuAbierto(false)}></div>}

      <aside className={`ts-sidebar d-flex flex-column p-3 text-white ${menuAbierto ? "abierto" : ""}`}>
        <div className="mb-4 px-2 d-flex justify-content-between align-items-center">
          <Logo claro />
          <button className="btn btn-sm text-white d-lg-none" onClick={() => setMenuAbierto(false)} aria-label="Cerrar menú">
            <i className="bi bi-x-lg"></i>
          </button>
        </div>
        <nav className="nav flex-column gap-1 flex-grow-1">
          {opciones.map((o) => (
            <NavLink key={o.ruta} to={o.ruta} end={o.ruta === "/"} className="nav-link"
                     onClick={() => setMenuAbierto(false)}>
              <i className={`bi ${o.icono} me-2`}></i>{o.texto}
            </NavLink>
          ))}
        </nav>
        <button className="btn btn-outline-light btn-sm w-100" onClick={salir}>
          <i className="bi bi-box-arrow-right me-1"></i>Cerrar sesión
        </button>
      </aside>

      <div className="flex-grow-1 d-flex flex-column min-vh-100" style={{ minWidth: 0 }}>
        <header className="ts-topbar d-flex align-items-center gap-3 px-3 px-lg-4">
          <button className="btn btn-light d-lg-none" onClick={() => setMenuAbierto(true)} aria-label="Abrir menú">
            <i className="bi bi-list"></i>
          </button>
          <div className="fw-semibold text-truncate">
            {actual && <><i className={`bi ${actual.icono} me-2 text-primary`}></i>{actual.texto}</>}
          </div>
          <div className="ms-auto d-flex align-items-center gap-3">
            {usuario.permisos.recibe_alertas && <Campana />}
            <Link to="/perfil" className="d-flex align-items-center gap-2 text-decoration-none text-reset" title="Mi perfil">
              <div className="ts-avatar">{iniciales(usuario.nombre)}</div>
              <div className="d-none d-sm-block lh-sm">
                <div className="small fw-semibold">{usuario.nombre}</div>
                <div className="small text-muted">{usuario.rol_nombre}</div>
              </div>
            </Link>
          </div>
        </header>

        <main className="flex-grow-1 p-3 p-lg-4">
          <Outlet />
        </main>
        <footer className="text-center small text-muted py-3">
          TechSolutions S.A. · Plataforma de gestión empresarial para pymes · {new Date().getFullYear()}
        </footer>
      </div>
    </div>
  );
}
