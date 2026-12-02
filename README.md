# TechSolutions · Plataforma de Gestión Empresarial para Pymes

Aplicación web que integra **pagos, reportes financieros, inventario, pedidos, políticas de precios y catálogo** para pymes peruanas. Está construida con **Django REST Framework + React + MySQL** y aplica **8 patrones de diseño GoF** y los **9 patrones GRASP**, con **183 pruebas unitarias automatizadas**. Integra APIs externas reales: **Mercado Pago** (pago con tarjeta) y **Decolecta / RENIEC** (búsqueda de clientes por DNI).

> Evaluación final · **Patrones de Diseño de Software** · Escuela de Tecnología Zegel · 2026
> Docente: **Jacobo Huamán Pedro Martín**

| Integrantes |
|---|
| Jackelinne Rossmery Pazo Pazo |
| Jhon Edison Villarreal Caleni |
| Giovanni Elviss Sucapuca Hancco |
| Karen Cecilia Sandoval Purizaca |

**Prototipo en Figma:** https://www.figma.com/design/mvVDHPN2MpPgBxpnFKnoe0/Sin-t%C3%ADtulo?node-id=1-2
**Repositorio:** https://github.com/USUARIO/techsolutions-patrones

---

## Índice
1. [Problema y solución](#1-problema-y-solución)
2. [Patrones de diseño aplicados](#2-patrones-de-diseño-aplicados)
3. [Patrones GRASP](#3-patrones-grasp)
4. [Arquitectura](#4-arquitectura)
5. [Tecnologías](#5-tecnologías)
6. [Estructura del repositorio](#6-estructura-del-repositorio)
7. [Instalación y configuración del entorno](#7-instalación-y-configuración-del-entorno)
8. [Ejecución](#8-ejecución)
9. [Pruebas](#9-pruebas)
10. [Guía de uso y demostración](#10-guía-de-uso-y-demostración)
11. [API REST](#11-api-rest)
12. [Control de versiones](#12-control-de-versiones)

---

## 1. Problema y solución

| Problema de las pymes | Requerimiento | Solución implementada |
|---|---|---|
| Cada cliente usa una pasarela de pago distinta (PayPal, Yape, Plin) | RF1, RF2 | Un adaptador por pasarela detrás de una interfaz común; el administrador las habilita o deshabilita |
| Los reportes financieros no tienen control de acceso | RF3, RF4 | Un proxy valida el rol (solo Gerente o Contador), usa caché, carga perezosa y auditoría |
| Se pierden ventas por falta de alertas de stock | RF5, RF6 | Un observador notifica a Gerente y Compras cuando el stock cruza el mínimo configurable |
| No hay historial de pedidos ni forma de revertir errores | RF7, RF8 | Las acciones son comandos con historial y cola; el memento permite deshacer o restaurar |
| Se necesitan precios flexibles | RF9, RF10 | Estrategias intercambiables: estándar, descuento y dinámico (demanda y temporada) |
| Los catálogos grandes son lentos de navegar | RF11, RF12 | Un iterador perezoso con filtros, orden y paginación que no expone la colección |

---

## 2. Patrones de diseño aplicados

| Patrón | Tipo | RF | Archivo principal | Qué resuelve |
|---|---|---|---|---|
| **Adapter** | Estructural | RF1–RF2 | `backend/apps/pagos/adaptadores.py` | `PayPalAdapter`, `YapeAdapter`, `PlinAdapter` y **`MercadoPagoAdapter`** (SDK oficial, tarjeta tokenizada) traducen interfaces incompatibles a `PasarelaPago`. Con `@registrar_pasarela` se agrega una pasarela nueva **sin modificar el código cliente**. También `DecolectaAdapter` (`usuarios/consulta_dni.py`) traduce la API de DNI (RENIEC) |
| **Proxy** | Estructural | RF3–RF4 | `backend/apps/reportes/servicios.py` | `ProxyReportes` es un *sustituto inteligente* de `ServicioReportesReal`: protección por rol, **carga perezosa**, **caché** (5 min, invalidada por señales) y auditoría de accesos; la descarga en PDF/Excel también pasa por el proxy. `ProxyConsultaDNI` agrega caché de 24 h a la consulta de DNI |
| **Observer** | Comportamiento | RF5–RF6 | `backend/apps/inventario/observador.py` | `SujetoInventario` notifica a `AlertaStockBajoObserver` y a `RegistroMovimientoObserver` (relación uno a muchos). La alerta sale solo cuando el stock *cruza* el mínimo |
| **Command** | Comportamiento | RF7 | `backend/apps/pedidos/comandos.py`, `invocador.py` | Crear, procesar, aplicar descuento, cancelar y pagar son objetos comando; el invocador los registra en el historial y permite **encolarlos** |
| **Memento** | Comportamiento | RF8 | `backend/apps/pedidos/memento.py` | `PedidoMemento` (inmutable) guarda el estado antes de cada comando; se puede deshacer o restaurar manteniendo el **stock consistente** |
| **State** | Comportamiento | RF7–RF8 | `backend/apps/pedidos/estados.py` | `Creado → Procesado → Pagado / Cancelado`: el pedido **cambia su comportamiento según su estado** (por ejemplo, no se puede pagar dos veces ni cancelar un pedido pagado) |
| **Strategy** | Comportamiento | RF9–RF10 | `backend/apps/precios/estrategias.py` | `PrecioEstandar`, `PrecioDescuentoPorcentual` y `PrecioDinamico` son intercambiables en `CalculadoraPrecios`; el administrador elige la vigente |
| **Iterator** | Comportamiento | RF11–RF12 | `backend/apps/catalogo/iteradores.py` | `ColeccionProductos` crea `IteradorCatalogo` (siguiente, anterior, ir a página, `for`). Trae solo la página pedida (máximo 2 consultas) |

**Integración entre patrones:** procesar un pedido (Command + State) descuenta stock y dispara el Observer. El precio de cada ítem lo calcula la Strategy vigente. Pagar usa el Adapter. Cada pago invalida la caché del Proxy. El catálogo (Iterator) muestra el precio final de la Strategy.

---

## 3. Patrones GRASP

| Patrón GRASP | Dónde se aplica |
|---|---|
| **Controlador** | Las vistas (`views.py`) solo reciben HTTP y delegan en servicios o invocadores; no tienen reglas de negocio |
| **Experto en información** | `Producto.esta_bajo_minimo()`, `Pedido.total()`, `Usuario.puede_ver_reportes_completos()` |
| **Creador** | `crear_comando()`, `RegistroPasarelas.obtener()`, `ColeccionProductos.crear_iterador()` |
| **Bajo acoplamiento** | `ServicioPagos` depende de `PasarelaPago`, no de los SDK; reportes escucha señales sin que pagos lo conozca |
| **Alta cohesión** | Una app Django por dominio: pagos, reportes, inventario, pedidos, precios, catálogo, usuarios |
| **Polimorfismo** | Adaptadores, estados, estrategias y observadores en lugar de `if/elif` por tipo |
| **Fabricación pura** | `InvocadorPedidos`, `ServicioInventario`, `ServicioPrecios`, `RegistroPasarelas` |
| **Indirección** | El proxy entre la vista y el servicio real; `servicios/api.js` entre las pantallas y el backend |
| **Variaciones protegidas** | Registros extensibles de pasarelas y estrategias: se agregan sin tocar lo existente (con pruebas que lo demuestran) |

---

## 4. Arquitectura

```mermaid
flowchart LR
    subgraph Frontend [Frontend · React + Vite]
        UI[Pantallas por rol<br/>Bootstrap + SweetAlert2] --> API[servicios/api.js]
    end
    subgraph Backend [Backend · Django REST Framework]
        V[Vistas · GRASP Controlador] --> S[Servicios / Invocador]
        S --> P1[Adapter · Proxy · Observer<br/>Command · Memento · State<br/>Strategy · Iterator]
        P1 --> M[Modelos · Django ORM]
    end
    API -- JSON + Token --> V
    M --> DB[(MySQL 8<br/>utf8mb4)]
```

Arquitectura en **3 capas** (presentación, negocio y datos) comunicadas por API REST con autenticación por token. La seguridad real está en el backend: el frontend solo oculta opciones según el rol.

---

## 5. Tecnologías

| Capa | Tecnología | Versión |
|---|---|---|
| Backend | Python | 3.12 o superior |
| | Django | 5.2 LTS |
| | Django REST Framework | 3.18 |
| | django-cors-headers | 4.9 |
| Base de datos | MySQL (conector `mysqlclient`) | 8.0 o superior |
| Pruebas | pytest + pytest-django | 9.x / 4.x |
| Frontend | React + Vite | 19 / 8 |
| | React Router | 7 |
| | Bootstrap + Bootstrap Icons | 5.3 / 1.13 |
| | SweetAlert2 | 11 |
| Diseño | Figma (wireframes y prototipo) | — |
| Control de versiones | Git + GitHub | — |

---

## 6. Estructura del repositorio

```
techsolutions/
├── backend/                       # API REST (Django)
│   ├── apps/
│   │   ├── usuarios/              # Usuarios, 6 roles, login por token, permisos
│   │   ├── catalogo/              # Productos · ITERATOR · comando cargar_demo
│   │   ├── pagos/                 # Pasarelas · ADAPTER
│   │   ├── reportes/              # Reportes financieros · PROXY
│   │   ├── inventario/            # Stock y alertas · OBSERVER
│   │   ├── pedidos/               # Pedidos · COMMAND + MEMENTO + STATE
│   │   └── precios/               # Políticas de precios · STRATEGY
│   ├── config/                    # settings.py, urls.py
│   ├── tests/                     # 183 pruebas unitarias (pytest)
│   ├── .env.example               # Variables de entorno (sin secretos)
│   ├── requirements.txt
│   └── manage.py
├── frontend/                      # Interfaz web (React + Vite)
│   └── src/
│       ├── componentes/           # Layout, Logo, Campana, GraficoBarras, EstadoBadge…
│       ├── context/               # Sesión del usuario
│       ├── paginas/               # Login, Panel, Catálogo, Pedidos, Inventario, Reportes, Configuración, Perfil
│       └── servicios/             # api.js, alertas.js (SweetAlert2), pago.js, formato.js
├── docs/                          # Informe PDF, diagramas UML y evidencias
│   ├── diagramas/
│   └── evidencias/
└── README.md
```

---

## 7. Instalación y configuración del entorno

### Requisitos previos
- **Python 3.12+** (al instalarlo, marcar *Add Python to PATH*)
- **Node.js 20+**
- **MySQL Server 8** (y opcionalmente MySQL Workbench)
- **Git**

### 7.1 Clonar el repositorio
```bash
git clone https://github.com/USUARIO/techsolutions-patrones.git
cd techsolutions-patrones
```

### 7.2 Crear la base de datos (MySQL Workbench o consola)
```sql
CREATE DATABASE IF NOT EXISTS techsolutions CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 7.3 Backend
```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

python -m pip install -r requirements.txt
copy .env.example .env          # Linux/macOS: cp .env.example .env
```
Edita `backend/.env` y coloca tu contraseña de MySQL:
```
DB_ENGINE=mysql
DB_NAME=techsolutions
DB_USER=root
DB_PASSWORD="tu_contraseña"
DB_HOST=127.0.0.1
DB_PORT=3306
```
> Para una prueba rápida sin MySQL, usa `DB_ENGINE=sqlite`.

**APIs externas (opcionales).** Sin estas llaves el sistema funciona igual: Mercado Pago aparece como "falta configurar llaves" y el DNI usa un servicio simulado (DNIs demo 70000001 a 70000005).
```
MERCADOPAGO_PUBLIC_KEY=TEST-...        # mercadopago.com.pe/developers → Credenciales de prueba
MERCADOPAGO_ACCESS_TOKEN=TEST-...
DECOLECTA_TOKEN=...                    # decolecta.com/profile (consulta DNI · RENIEC)
```
Tarjeta de prueba de Mercado Pago: `5031 7557 3453 0604`, CVV `123`, vencimiento `11/30`, titular `APRO` (aprobado) u `OTHE` (rechazado).

Crea las tablas y carga los datos de demostración (6 usuarios, 18 productos, 3 pasarelas y 6 pedidos de ejemplo en distintos estados):
```bash
python manage.py migrate
python manage.py cargar_demo
```

### 7.4 Frontend
```bash
cd ../frontend
npm install
```

---

## 8. Ejecución

Se usan **dos terminales**:

| Terminal | Comandos | URL |
|---|---|---|
| Backend | `cd backend` → `.venv\Scripts\activate` → `python manage.py runserver` | http://127.0.0.1:8000 (panel `/admin`) |
| Frontend | `cd frontend` → `npm run dev` | **http://localhost:5173** |

### Usuarios de demostración (clave: `demo12345`)

| Usuario | Rol | Puede |
|---|---|---|
| `admin` | Administrador | **Gestionar usuarios** (crear, rol, activar/desactivar, clave), configurar pasarelas (RF2) y la estrategia de precios (RF10); gestionar inventario y pedidos |
| `gerente` | Gerente | Ver reportes completos (RF4), recibir alertas de stock (RF5), gestionar pedidos |
| `contador` | Contador | Ver reportes completos (RF4) |
| `compras` | Personal de Compras | Configurar mínimos (RF6), registrar entradas y salidas, recibir alertas (RF5) |
| `vendedor` | Vendedor | Registrar ventas **a nombre de un cliente buscado por DNI** (queda como responsable), procesar, descontar, cancelar, deshacer y cobrar |
| `cliente` (DNI 70000001) | Cliente | Comprar desde el catálogo, **confirmar y pagar** sus pedidos (también los que le registró un vendedor), descargar su **boleta PDF** |

---

## 9. Pruebas

```bash
cd backend
pytest
```
Resultado: **183 passed**. Las APIs externas (Mercado Pago y Decolecta) se prueban con dobles simulados: no necesitan internet ni llaves. Con MySQL, pytest crea y borra automáticamente la base `test_techsolutions`.

| Archivo | Pruebas | Qué verifica |
|---|---|---|
| `test_pagos_adapter.py` | 14 | Adaptadores, resultado uniforme, pasarela nueva sin modificar el cliente, RF2 por rol |
| `test_reportes_proxy.py` | 15 | Acceso por rol, carga perezosa, caché, invalidación, auditoría |
| `test_inventario_observer.py` | 12 | Notificación uno a muchos, suscribir y desuscribir, alerta sin duplicados, RF6 |
| `test_pedidos_command_memento_state.py` | 20 | Transiciones de estado, historial, cola de comandos, deshacer y restaurar con stock consistente, atomicidad |
| `test_pedidos_pago.py` | 10 | Pago con monto calculado en el servidor, comprobante, rechazo, doble pago, pedido ajeno |
| `test_precios_strategy.py` | 15 | Tres estrategias, cambio en tiempo de ejecución, estrategia nueva, RF10 |
| `test_catalogo_iterator.py` | 16 | Paginación, filtros, orden, colección oculta, máximo 2 consultas por página |
| `test_cliente_y_perfil.py` | 14 | Compra del cliente (confirmar y pagar, solo sus pedidos), perfil y cambio de contraseña |
| `test_pagos_mercadopago.py` | 9 | Adapter sobre el SDK oficial de Mercado Pago: traducción, monto del servidor, idempotencia, rechazo, sin conexión |
| `test_descargas.py` | 10 | Boleta PDF, reporte en PDF y Excel, detalle de pagos, descarga protegida por el Proxy |
| `test_clientes_dni.py` | 15 | Adapter Decolecta (RENIEC), Proxy con caché, registro de cliente, venta con responsable |
| `test_gestion_usuarios.py` | 17 | Gestión de usuarios por el administrador: crear, editar rol, activar/desactivar, restablecer clave, reglas de seguridad |
| `test_usuarios.py` / `test_catalogo.py` / `test_auth.py` | 16 | Roles y permisos, stock mínimo, login por token |

Los casos CP01–CP12 del informe tienen pruebas con el prefijo `test_cp01_…` a `test_cp12_…`.

---

## 10. Guía de uso y demostración

| Patrón | Usuario | Pasos | Resultado esperado |
|---|---|---|---|
| Iterator | `vendedor` | Catálogo → filtros → Siguiente / Anterior | Página *N de M*, productos filtrados y ordenados |
| Command + State | `vendedor` | Agregar productos → Crear pedido → Descuento → Procesar | El historial registra cada comando; los botones cambian según el estado |
| Memento | `vendedor` | Pedido procesado → Deshacer o restaurar desde el historial | Vuelve a CREADO y el stock se devuelve |
| Adapter | `cliente` | Catálogo → Crear pedido → *Sí, pagar ahora* → Plin `912345678` | Boleta **B001-…**; Yape se desactiva sobre S/ 500 y un celular inválido es rechazado y queda registrado |
| Observer | `compras` | Inventario → salida de 6 unidades del Monitor LG | Aviso *"alerta enviada"*; la campana 🔔 de Gerente y Compras muestra la alerta |
| Proxy | `vendedor` / `gerente` | Reportes | Vendedor: acceso denegado. Gerente: "Calculado ahora" y luego **"Desde caché"** |
| Strategy | `admin` | Configuración → Descuento 15 % → Guardar | El catálogo muestra los precios con 15 % menos y el precio original tachado |
| Adapter (API real) | `vendedor` | Catálogo → Cliente: escribir un DNI → 🔍 | Los nombres se llenan desde RENIEC (Decolecta); la venta queda con "Atendido por" |
| Adapter (API real) | `cliente` | Pagar → Tarjeta (Mercado Pago) → tarjeta de prueba APRO | Pago aprobado con referencia **MP-…** |
| Proxy + descargas | `gerente` | Reportes → PDF / Excel | Archivo con detalle de pagos, cliente y responsable; la descarga queda auditada |
| Gestión de usuarios | `admin` | Usuarios → Nuevo usuario / interruptor Activo | El usuario desactivado ve "Tu cuenta está desactivada" |

---

## 11. API REST

Todas las rutas (salvo el login) requieren la cabecera `Authorization: Token <token>`.

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/auth/login/` | Login: devuelve token y permisos |
| GET | `/api/catalogo/productos/?q=&categoria=&orden=&pagina=&tamano=` | Catálogo paginado (Iterator) |
| GET / POST | `/api/pedidos/` | Listar o crear pedidos |
| POST | `/api/pedidos/<id>/procesar/` · `aplicar_descuento/` · `cancelar/` | Comandos sobre el pedido |
| POST | `/api/pedidos/<id>/pagar/` | Pagar (el monto lo calcula el servidor) |
| POST | `/api/pedidos/<id>/checkout/` | Confirmar y pagar en un paso (cliente) |
| GET / PATCH | `/api/auth/perfil/` | Ver o editar el perfil y el resumen de compras |
| POST | `/api/auth/cambiar-clave/` | Cambiar contraseña (renueva el token) |
| POST | `/api/pedidos/<id>/deshacer/` · `restaurar/` | Memento |
| POST | `/api/pedidos/lote/` | Cola de comandos |
| GET / PATCH | `/api/pagos/pasarelas/` · `/api/pagos/pasarelas/<codigo>/` | Pasarelas (RF2) |
| GET | `/api/reportes/ventas/?dias=30` · `/api/reportes/inventario/` | Reportes (Proxy) |
| GET / PATCH / POST | `/api/inventario/productos/` · `<id>/minimo/` · `<id>/movimiento/` | Inventario (Observer) |
| GET | `/api/inventario/notificaciones/` | Alertas del usuario |
| GET / PUT | `/api/precios/configuracion/` | Estrategia vigente (RF10) |
| GET | `/api/precios/simular/<id>/` | Compara las 3 estrategias |
| GET | `/api/pedidos/<id>/boleta/` | Boleta de venta en PDF (pedido pagado) |
| GET | `/api/reportes/<tipo>/exportar/?formato=pdf\|xlsx` | Reporte descargable (pasa por el Proxy) |
| GET / POST | `/api/clientes/` · `/api/clientes/dni/<dni>/` | Buscar y registrar clientes por DNI (API Decolecta) |
| GET / POST / PATCH | `/api/usuarios/` · `<id>/` · `<id>/estado/` · `<id>/clave/` | Gestión de usuarios (solo Administrador) |

---

## 12. Control de versiones

- Rama principal: `main`. Cada funcionalidad se registró en commits pequeños con prefijos convencionales: `feat:`, `fix:`, `test:`, `style:`, `docs:`, `chore:`.
- Archivos excluidos por `.gitignore`: `.venv/`, `node_modules/`, `.env` (credenciales), `db.sqlite3`, `__pycache__/`.
- La versión entregada lleva la etiqueta **`v1.0`**.

```bash
git log --oneline     # historial de la evolución del proyecto
```
