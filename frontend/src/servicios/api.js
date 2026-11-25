// Cliente HTTP único para hablar con el backend Django.
// GRASP Indirección: las pantallas no usan fetch directamente,
// pasan por aquí (token, URL base y manejo de errores en un solo lugar).

const URL_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";

export function obtenerToken() {
  return localStorage.getItem("ts_token");
}

export function guardarToken(token) {
  if (token) localStorage.setItem("ts_token", token);
  else localStorage.removeItem("ts_token");
}

async function solicitud(metodo, ruta, datos) {
  const cabeceras = { "Content-Type": "application/json" };
  const token = obtenerToken();
  if (token) cabeceras.Authorization = `Token ${token}`;

  const respuesta = await fetch(`${URL_BASE}${ruta}`, {
    method: metodo,
    headers: cabeceras,
    body: datos ? JSON.stringify(datos) : undefined,
  });

  const cuerpo = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) {
    const error = new Error(cuerpo.detail || `Error ${respuesta.status}`);
    error.status = respuesta.status;
    error.datos = cuerpo;
    throw error;
  }
  return cuerpo;
}

export const api = {
  get: (ruta) => solicitud("GET", ruta),
  post: (ruta, datos) => solicitud("POST", ruta, datos),
  put: (ruta, datos) => solicitud("PUT", ruta, datos),
  patch: (ruta, datos) => solicitud("PATCH", ruta, datos),
};