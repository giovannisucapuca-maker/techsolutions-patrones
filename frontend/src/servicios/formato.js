// Funciones de formato reutilizables (moneda y fechas en formato peruano).
export function soles(valor) {
  return "S/ " + Number(valor || 0).toLocaleString("es-PE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

export function fecha(valor) {
  return valor ? new Date(valor).toLocaleString("es-PE", { dateStyle: "short", timeStyle: "short" }) : "—";
}
