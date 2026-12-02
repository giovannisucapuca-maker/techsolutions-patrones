// Si no hay sesión, redirige al login.
// (La seguridad real está en el backend: esto solo mejora la navegación).
import { Navigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";

export default function RutaProtegida({ children }) {
  const { usuario, cargando } = useAuth();
  if (cargando) {
    return <div className="d-flex vh-100 justify-content-center align-items-center">
      <div className="spinner-border text-primary"></div>
    </div>;
  }
  return usuario ? children : <Navigate to="/login" replace />;
}
