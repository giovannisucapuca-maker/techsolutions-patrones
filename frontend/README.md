# Frontend · TechSolutions

Interfaz web en **React 19 + Vite**, con **Bootstrap 5**, **Bootstrap Icons** y **SweetAlert2**.

```bash
npm install      # instalar dependencias
npm run dev      # http://localhost:5173
npm run build    # compilación de producción en dist/
```

El backend debe estar corriendo en `http://127.0.0.1:8000`. Para usar otra URL, crea `frontend/.env` con:
```
VITE_API_URL=http://127.0.0.1:8000/api
```

| Carpeta | Contenido |
|---|---|
| `src/servicios/` | `api.js` (cliente HTTP con token), `alertas.js` (SweetAlert2), `formato.js` |
| `src/context/` | `AuthContext` (sesión) |
| `src/componentes/` | Layout con menú por rol, Logo, Campana de alertas, GraficoBarras, EstadoBadge |
| `src/paginas/` | Login, Panel, Catálogo (Iterator), Pedidos (Command/Memento/State/Adapter), Inventario (Observer), Reportes (Proxy), Configuración (Adapter/Strategy) |

Consulta el README principal en la raíz del repositorio para la instalación completa.
