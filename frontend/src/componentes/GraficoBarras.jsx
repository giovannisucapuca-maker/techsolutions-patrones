// Gráfico de barras horizontales (una sola serie). Por defecto se ordena de
// mayor a menor; con ordenar={false} respeta el orden natural (ej. estados).
// Barras finas con extremo redondeado, valor al final de cada barra y
// tooltip al pasar el mouse. Si no hay datos muestra un estado vacío.
import { useState } from "react";

export default function GraficoBarras({ datos, formato = (v) => v, vacio = "Sin datos para mostrar", ordenar = true }) {
  const [activo, setActivo] = useState(null);
  const filas = ordenar ? [...datos].sort((a, b) => b.valor - a.valor) : datos;
  const maximo = Math.max(...filas.map((f) => f.valor), 0);

  if (filas.length === 0 || maximo === 0) {
    return <div className="ts-vacio"><i className="bi bi-bar-chart"></i><span>{vacio}</span></div>;
  }

  return (
    <div className="ts-barras" role="table">
      {filas.map((f) => (
        <div key={f.etiqueta} role="row" className={`ts-barra-fila ${activo === f.etiqueta ? "activa" : ""}`}
             onMouseEnter={() => setActivo(f.etiqueta)} onMouseLeave={() => setActivo(null)}>
          <span role="cell" className="ts-barra-etiqueta">{f.etiqueta}</span>
          <div role="cell" className="ts-barra-pista">
            <div className="ts-barra" style={{ width: f.valor > 0 ? `${Math.max((f.valor / maximo) * 100, 2)}%` : 0 }}></div>
            <span className="ts-barra-valor">{formato(f.valor)}</span>
            {activo === f.etiqueta && f.detalle && <div className="ts-tooltip">{f.detalle}</div>}
          </div>
        </div>
      ))}
    </div>
  );
}
