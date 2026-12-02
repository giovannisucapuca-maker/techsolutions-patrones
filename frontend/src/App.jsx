import { Navigate, Route, Routes } from "react-router-dom";

import Layout from "./componentes/Layout";
import RutaProtegida from "./componentes/RutaProtegida";
import { useAuth } from "./context/AuthContext";
import Catalogo from "./paginas/Catalogo";
import Configuracion from "./paginas/Configuracion";
import Inventario from "./paginas/Inventario";
import Login from "./paginas/Login";
import Panel from "./paginas/Panel";
import Pedidos from "./paginas/Pedidos";
import Perfil from "./paginas/Perfil";
import Reportes from "./paginas/Reportes";
import Usuarios from "./paginas/Usuarios";

function SoloAdmin({ children }) {
  const { usuario } = useAuth();
  return usuario.permisos.es_admin ? children : <Navigate to="/" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<RutaProtegida><Layout /></RutaProtegida>}>
        <Route path="/" element={<Panel />} />
        <Route path="/catalogo" element={<Catalogo />} />
        <Route path="/pedidos" element={<Pedidos />} />
        <Route path="/inventario" element={<Inventario />} />
        <Route path="/reportes" element={<Reportes />} />
        <Route path="/perfil" element={<Perfil />} />
        <Route path="/usuarios" element={<SoloAdmin><Usuarios /></SoloAdmin>} />
        <Route path="/configuracion" element={<SoloAdmin><Configuracion /></SoloAdmin>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
