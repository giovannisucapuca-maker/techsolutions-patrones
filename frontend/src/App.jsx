import { Navigate, Route, Routes } from "react-router-dom";

import Layout from "./componentes/Layout";
import RutaProtegida from "./componentes/RutaProtegida";
import Login from "./paginas/Login";
import Panel from "./paginas/Panel";

function EnConstruccion({ titulo }) {
  return <div className="alert alert-info"><i className="bi bi-tools me-2"></i>{titulo}: se construye en el Paso 12.</div>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<RutaProtegida><Layout /></RutaProtegida>}>
        <Route path="/" element={<Panel />} />
        <Route path="/catalogo" element={<EnConstruccion titulo="Catálogo" />} />
        <Route path="/pedidos" element={<EnConstruccion titulo="Pedidos" />} />
        <Route path="/inventario" element={<EnConstruccion titulo="Inventario" />} />
        <Route path="/reportes" element={<EnConstruccion titulo="Reportes" />} />
        <Route path="/configuracion" element={<EnConstruccion titulo="Configuración" />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}