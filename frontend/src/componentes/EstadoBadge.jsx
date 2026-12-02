// Etiqueta de color para el estado del pedido (patrón State en la interfaz).
const ESTILOS = {
  CREADO: { color: "primary", icono: "bi-pencil-square" },
  PROCESADO: { color: "warning", icono: "bi-gear" },
  PAGADO: { color: "success", icono: "bi-cash-coin" },
  CANCELADO: { color: "secondary", icono: "bi-x-circle" },
};

export default function EstadoBadge({ estado }) {
  const e = ESTILOS[estado] || { color: "dark", icono: "bi-question" };
  return (
    <span className={`badge text-bg-${e.color}`}>
      <i className={`bi ${e.icono} me-1`}></i>{estado}
    </span>
  );
}
