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

// Descarga un archivo protegido (PDF / Excel): se pide con el token y se
// guarda en el equipo con el nombre que envía el servidor.
async function descargar(ruta, nombrePorDefecto = "archivo") {
  const token = obtenerToken();
  const respuesta = await fetch(`${URL_BASE}${ruta}`, {
    headers: token ? { Authorization: `Token ${token}` } : {},
  });
  if (!respuesta.ok) {
    const cuerpo = await respuesta.json().catch(() => ({}));
    const error = new Error(cuerpo.detail || `Error ${respuesta.status}`);
    error.status = respuesta.status;
    throw error;
  }
  const disposicion = respuesta.headers.get("Content-Disposition") || "";
  const nombre = disposicion.match(/filename="?([^"]+)"?/)?.[1] || nombrePorDefecto;
  const url = URL.createObjectURL(await respuesta.blob());
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = nombre;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  URL.revokeObjectURL(url);
  return nombre;
}

export const api = {
  descargar,
  get: (ruta) => solicitud("GET", ruta),
  post: (ruta, datos) => solicitud("POST", ruta, datos),
  put: (ruta, datos) => solicitud("PUT", ruta, datos),
  patch: (ruta, datos) => solicitud("PATCH", ruta, datos),
};
