// Estado global de la sesión: usuario conectado, login y logout.
import { createContext, useContext, useEffect, useState } from "react";

import { api, guardarToken, obtenerToken } from "../servicios/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null);
  const [cargando, setCargando] = useState(() => Boolean(obtenerToken()));

  // Al abrir la app, si hay token guardado, recupera al usuario.
  useEffect(() => {
    if (!obtenerToken()) return;
    api.get("/auth/yo/")
      .then(setUsuario)
      .catch(() => guardarToken(null))
      .finally(() => setCargando(false));
  }, []);

  async function login(username, password) {
    const datos = await api.post("/auth/login/", { username, password });
    guardarToken(datos.token);
    setUsuario(datos.usuario);
    return datos.usuario;
  }

  async function logout() {
    try {
      await api.post("/auth/logout/");
    } finally {
      guardarToken(null);
      setUsuario(null);
    }
  }

  return (
    <AuthContext.Provider value={{ usuario, setUsuario, cargando, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
