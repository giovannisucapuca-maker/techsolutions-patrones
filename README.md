# TechSolutions · Plataforma de Gestión Empresarial para Pymes

Aplicación web que reúne en un solo sistema **ventas, pagos, inventario, reportes financieros, precios, catálogo y usuarios** para pequeñas y medianas empresas del Perú. Está construida con **Django REST Framework + React + MySQL**, aplica **8 patrones de diseño GoF** y los **9 patrones GRASP**, se conecta con **APIs externas reales** (Mercado Pago y RENIEC vía Decolecta) y cuenta con **195 pruebas unitarias automatizadas**.

> Evaluación final · **Patrones de Diseño de Software** · Escuela de Tecnología **Zegel** · 2026
> Docente: **Jacobo Huamán Pedro Martín**

| Integrantes |
|---|
| Jackelinne Rossmery Pazo Pazo |
| Jhon Edison Villarreal Caleni |
| Giovanni Elviss Sucapuca Hancco |
| Karen Cecilia Sandoval Purizaca |

- **Repositorio:** https://github.com/giovannisucapuca-maker/techsolutions-patrones
- **Prototipo en Figma:** https://www.figma.com/design/mvVDHPN2MpPgBxpnFKnoe0/Sin-t%C3%ADtulo?node-id=1-2

---

## Índice
1. [Problema y solución](#1-problema-y-solución)
2. [Funcionalidades por rol](#2-funcionalidades-por-rol)
3. [Patrones de diseño GoF](#3-patrones-de-diseño-gof)
4. [Patrones GRASP](#4-patrones-grasp)
5. [Arquitectura](#5-arquitectura)
6. [Tecnologías](#6-tecnologías)
7. [Estructura del repositorio](#7-estructura-del-repositorio)
8. [Base de datos](#8-base-de-datos)
9. [Instalación paso a paso](#9-instalación-paso-a-paso)
10. [Ejecución y usuarios de prueba](#10-ejecución-y-usuarios-de-prueba)
11. [APIs externas](#11-apis-externas)
12. [Pruebas automatizadas](#12-pruebas-automatizadas)
13. [Guía de demostración](#13-guía-de-demostración)
14. [API REST](#14-api-rest)
15. [Seguridad](#15-seguridad)
16. [Problemas encontrados y soluciones](#16-problemas-encontrados-y-soluciones)
17. [Control de versiones](#17-control-de-versiones)
18. [Despliegue en PythonAnywhere](#18-despliegue-en-pythonanywhere)

---

## 1. Problema y solución

TechSolutions S.A. necesita una plataforma para pymes que hoy trabajan con herramientas separadas: cobran por distintos medios, no controlan quién ve sus finanzas, se quedan sin stock sin darse cuenta y no pueden corregir errores en sus pedidos. El caso define 12 requerimientos funcionales (RF1–RF12) y cada par se resolvió con un patrón de diseño:

| Problema de las pymes | RF | Solución implementada | Patrón |
|---|---|---|---|
| Cada cliente paga con un medio distinto (PayPal, Yape, Plin, tarjeta) | RF1, RF2 | Un adaptador por pasarela detrás de una interfaz común; el administrador las habilita o deshabilita | **Adapter** |
| Los reportes financieros no tienen control de acceso | RF3, RF4 | Un proxy valida el rol (solo Gerente o Contador), guarda en caché, carga el servicio solo cuando hace falta y audita cada acceso | **Proxy** |
| Se pierden ventas por falta de stock | RF5, RF6 | Un observador avisa a Gerente y Compras cuando el stock baja del mínimo configurable | **Observer** |
| No hay historial de pedidos ni forma de corregir errores | RF7, RF8 | Cada acción es un comando con historial y cola; el memento permite deshacer o restaurar | **Command + Memento + State** |
| Se necesitan precios flexibles | RF9, RF10 | Estrategias intercambiables: estándar, descuento y dinámico (demanda y temporada) | **Strategy** |
| Los catálogos grandes son lentos de navegar | RF11, RF12 | Un iterador que trae solo la página pedida, con filtros y orden | **Iterator** |

---

## 2. Funcionalidades por rol

El sistema tiene **6 roles**. Cada uno ve solo las opciones que le corresponden y, además, **el backend valida cada permiso** (aunque alguien intente llamar a la API directamente).

| Rol | Qué puede hacer |
|---|---|
| **Administrador** | Gestionar usuarios (crear, cambiar rol, activar o desactivar, restablecer contraseña) · habilitar pasarelas de pago (RF2) · elegir la política de precios (RF10) · vender y gestionar inventario |
| **Gerente** | Ver reportes financieros completos y descargarlos en PDF o Excel (RF4) · recibir alertas de stock (RF5) · vender y gestionar pedidos |
| **Contador** | Ver y descargar reportes financieros (RF4) |
| **Compras** | Configurar el stock mínimo (RF6) · registrar entradas y salidas · recibir alertas de stock (RF5) |
| **Vendedor** | Registrar ventas **a nombre de un cliente buscado por DNI** (queda como responsable de la venta) · procesar, aplicar descuentos, cancelar, deshacer y cobrar pedidos · descargar boletas |
| **Cliente** | Comprar desde el catálogo · confirmar y pagar sus pedidos (también los que le registró un vendedor) · descargar su boleta en PDF · editar su perfil y cambiar su contraseña |

**Funciones destacadas**
- 💳 **Pagos:** PayPal, Yape (límite S/ 500 por operación), Plin y **tarjeta con Mercado Pago** (API real). El monto siempre lo calcula el servidor.
- 🧾 **Boleta de venta en PDF** con número correlativo (`B001-000001`), DNI del cliente y "Atendido por".
- 🪪 **Búsqueda de clientes por DNI** con la API de Decolecta (datos RENIEC): los nombres se llenan solos.
- 📊 **Reportes** de ventas e inventario con gráficos, detalle de pagos, ventas por responsable y **descarga en PDF y Excel**.
- 🔔 **Campana de alertas** de stock bajo en tiempo real para Gerente y Compras.
- ↩️ **Deshacer y restaurar** pedidos desde su historial de comandos.
- 👥 **Gestión de usuarios** con reglas de seguridad (nunca queda el sistema sin administrador).
- 👁️ Mostrar u ocultar contraseñas con el botón del ojo · alertas visuales con **SweetAlert2** · diseño adaptable a celular.

---

## 3. Patrones de diseño GoF

| Patrón | Tipo | RF | Archivo principal | Cómo se aplica |
|---|---|---|---|---|
| **Adapter** | Estructural | RF1–RF2 | `backend/apps/pagos/adaptadores.py` · `adaptador_mercadopago.py` · `apps/usuarios/consulta_dni.py` | `PayPalAdapter`, `YapeAdapter`, `PlinAdapter` y `MercadoPagoAdapter` (SDK oficial) traducen interfaces incompatibles (moneda, formato, respuesta) a la interfaz común `PasarelaPago`. Con el decorador `@registrar_pasarela` se agrega una pasarela **sin modificar el código cliente**. `DecolectaAdapter` traduce la API de DNI al formato `DatosPersona` |
| **Proxy** | Estructural | RF3–RF4 | `backend/apps/reportes/servicios.py` · `apps/usuarios/consulta_dni.py` | `ProxyReportes` es un *sustituto inteligente* de `ServicioReportesReal`: **protección** por rol, **carga perezosa**, **caché** de 5 minutos (se invalida sola con cada pago) y **auditoría** de accesos. Las descargas PDF/Excel también pasan por él. `ProxyConsultaDNI` guarda en caché cada DNI consultado por 24 horas |
| **Observer** | Comportamiento | RF5–RF6 | `backend/apps/inventario/observador.py` | `SujetoInventario` notifica a varios observadores (uno a muchos): `AlertaStockBajoObserver` crea la alerta para Gerente y Compras y `RegistroMovimientoObserver` guarda el movimiento. La alerta sale **solo cuando el stock cruza el mínimo**, sin duplicados |
| **Command** | Comportamiento | RF7 | `backend/apps/pedidos/comandos.py` · `invocador.py` | Crear, procesar, aplicar descuento, cancelar y pagar son **objetos comando**. El `InvocadorPedidos` los ejecuta en una transacción, los registra en el historial y permite **encolarlos** y ejecutarlos en lote |
| **Memento** | Comportamiento | RF8 | `backend/apps/pedidos/memento.py` | `PedidoMemento` (inmutable) guarda el estado del pedido antes de cada comando. Se puede **deshacer** la última acción o **restaurar** cualquier punto del historial, devolviendo el stock correctamente |
| **State** | Comportamiento | RF7–RF8 | `backend/apps/pedidos/estados.py` | `CREADO → PROCESADO → PAGADO / CANCELADO`. **El pedido cambia su comportamiento según su estado**: un pedido creado acepta productos y descuentos; uno procesado solo puede pagarse o cancelarse; uno pagado ya no acepta cambios. Los botones de la pantalla salen del estado |
| **Strategy** | Comportamiento | RF9–RF10 | `backend/apps/precios/estrategias.py` | `PrecioEstandar`, `PrecioDescuentoPorcentual` y `PrecioDinamico` (+10 % por demanda alta, +15 % en temporada alta) son intercambiables dentro de `CalculadoraPrecios`. El administrador cambia la estrategia **en tiempo de ejecución** |
| **Iterator** | Comportamiento | RF11–RF12 | `backend/apps/catalogo/iteradores.py` | `ColeccionProductos` crea un `IteradorCatalogo` (siguiente, anterior, ir a página). Nunca expone la colección completa y trae **solo la página pedida** (máximo 2 consultas a la base de datos) |

### Cómo trabajan juntos
Una venta recorre casi todos los patrones:

1. El vendedor navega el catálogo (**Iterator**) y ve el precio calculado por la política vigente (**Strategy**).
2. Busca al cliente por DNI: la API externa se consulta mediante un **Adapter** con caché (**Proxy**).
3. Registra la venta: se crea el comando `CREAR` (**Command**) y se guarda un **Memento**.
4. Al procesar, el pedido pasa de `CREADO` a `PROCESADO` (**State**) y se descuenta el stock; si baja del mínimo se notifica a Gerente y Compras (**Observer**).
5. Al cobrar, la pasarela elegida se usa a través de su **Adapter**; el pago invalida la caché de reportes.
6. El gerente consulta el reporte a través del **Proxy**, que verifica su rol, usa la caché y registra el acceso.

---

## 4. Patrones GRASP

| Patrón GRASP | Dónde se aplica |
|---|---|
| **Controlador** | Las vistas (`views.py`, `gestion.py`, `clientes.py`) solo reciben la petición HTTP y la delegan a servicios o al invocador; no contienen reglas de negocio |
| **Experto en información** | Cada clase responde con sus propios datos: `Pedido.total()`, `Producto.esta_bajo_minimo()`, `Usuario.puede_vender()`, `Usuario.puede_ver_reportes_completos()` |
| **Creador** | `crear_comando()` crea el comando adecuado; `RegistroPasarelas.obtener()` crea el adaptador; `ColeccionProductos.crear_iterador()` crea el iterador |
| **Bajo acoplamiento** | `ServicioPagos` depende de la interfaz `PasarelaPago`, no de los SDK; la app de reportes escucha señales sin que la app de pagos la conozca |
| **Alta cohesión** | Una app de Django por tema (usuarios, catálogo, pagos, reportes, inventario, pedidos, precios); la boleta PDF y los exportadores tienen su propio módulo |
| **Polimorfismo** | Adaptadores, estados, estrategias, observadores y exportadores (PDF / Excel) en lugar de `if/elif` por tipo |
| **Fabricación pura** | `InvocadorPedidos`, `ServicioInventario`, `ServicioPrecios`, `RegistroPasarelas`, `ExportadorPDF`, `generar_boleta_pdf` |
| **Indirección** | El proxy entre la vista y el servicio real; `servicios/api.js` entre las pantallas de React y el backend |
| **Variaciones protegidas** | Agregar una pasarela, una estrategia o un proveedor de DNI no cambia el resto del sistema (hay pruebas que lo demuestran, por ejemplo cuando se agregó Mercado Pago) |

---

## 5. Arquitectura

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
    P1 -- SDK oficial --> MP[Mercado Pago]
    P1 -- HTTPS --> DEC[Decolecta · RENIEC]
```

- Arquitectura en **3 capas**: presentación (React), negocio (Django + patrones) y datos (MySQL).
- Se comunican por una **API REST** con autenticación por **token**.
- **La seguridad real está en el backend**: el frontend solo oculta las opciones que el rol no puede usar.

---

## 6. Tecnologías

| Capa | Tecnología | Versión | Uso |
|---|---|---|---|
| Backend | Python | 3.12 o superior | Lenguaje |
| | Django | 5.2 LTS | Framework web y ORM |
| | Django REST Framework | 3.18 | API REST y autenticación por token |
| | django-cors-headers | 4.9 | Permite que React llame a la API |
| | python-dotenv | 1.2 | Lee las claves del archivo `.env` |
| | mercadopago (SDK oficial) | 3.6 | Pagos con tarjeta |
| | requests | 2.x | Consulta de DNI a Decolecta |
| | reportlab · openpyxl | 5.x · 3.1 | Boleta y reportes en PDF · reportes en Excel |
| Base de datos | MySQL + `mysqlclient` | 8.0 o superior | Datos del sistema |
| Pruebas | pytest + pytest-django | 9.x / 4.x | 195 pruebas automatizadas |
| Frontend | React + Vite | 19 / 8 | Interfaz web |
| | React Router | 7 | Navegación entre pantallas |
| | Bootstrap + Bootstrap Icons | 5.3 / 1.13 | Diseño adaptable |
| | SweetAlert2 | 11 | Confirmaciones y mensajes |
| Diseño | Figma | — | Prototipo |
| Versiones | Git + GitHub | — | Historial del proyecto |

---

## 7. Estructura del repositorio

```
techsolutions-patrones/
├── backend/                         # API REST (Django)
│   ├── apps/
│   │   ├── usuarios/                # 6 roles, login por token, perfil, DNI, gestión de usuarios
│   │   │   ├── consulta_dni.py      #   ADAPTER + PROXY (API Decolecta / RENIEC)
│   │   │   ├── clientes.py          #   Buscar y registrar clientes por DNI
│   │   │   └── gestion.py           #   Gestión de usuarios (solo Administrador)
│   │   ├── catalogo/                # Productos · ITERATOR · comando cargar_demo
│   │   ├── pagos/                   # Pasarelas · ADAPTER (PayPal, Yape, Plin, Mercado Pago)
│   │   ├── reportes/                # Reportes · PROXY · exportación PDF y Excel
│   │   ├── inventario/              # Stock y alertas · OBSERVER
│   │   ├── pedidos/                 # Pedidos · COMMAND + MEMENTO + STATE · boleta PDF
│   │   └── precios/                 # Políticas de precios · STRATEGY
│   ├── config/                      # settings.py, urls.py
│   ├── tests/                       # 195 pruebas (pytest)
│   ├── .env.example                 # Plantilla de variables (sin claves)
│   ├── requirements.txt
│   └── manage.py
├── frontend/                        # Interfaz web (React + Vite)
│   └── src/
│       ├── componentes/             # Layout, Logo, Campana, GraficoBarras, SelectorCliente…
│       ├── context/                 # Sesión del usuario
│       ├── paginas/                 # Login, Panel, Catálogo, Pedidos, Inventario, Reportes,
│       │                            # Usuarios, Configuración, Perfil
│       └── servicios/               # api.js, alertas.js, pago.js, formato.js
├── docs/
│   ├── base_de_datos/               # Script SQL del esquema
│   ├── diagramas/                   # Diagramas UML y entidad-relación
│   └── evidencias/                  # Capturas de pantalla y pruebas
├── .gitignore
└── README.md
```

---

## 8. Base de datos

MySQL con codificación `utf8mb4`. Las tablas se crean con `python manage.py migrate` y el script de referencia está en `docs/base_de_datos/techsolutions_esquema.sql`.

| Tabla | Para qué sirve |
|---|---|
| `usuarios_usuario` | Usuarios, rol y DNI |
| `catalogo_categoria` · `catalogo_producto` | Catálogo, precios, stock y stock mínimo |
| `pedidos_pedido` | Pedido: cliente, responsable de venta, estado, descuento, datos del pago y boleta |
| `pedidos_itempedido` | Productos de cada pedido |
| `pedidos_registrocomando` | Historial de comandos con su **memento** (columna JSON) |
| `pagos_configuracionpasarela` | Pasarelas habilitadas o deshabilitadas (RF2) |
| `pagos_transaccion` | Cada intento de pago, aprobado o rechazado |
| `inventario_movimientoinventario` | Entradas y salidas de stock |
| `inventario_notificacion` | Alertas de stock bajo para cada usuario |
| `reportes_accesoreporte` | Auditoría de accesos a reportes (Proxy) |
| `precios_configuracionprecios` | Estrategia de precios vigente (RF10) |

Además están las tablas propias de Django (sesiones, permisos, tokens, migraciones).

---

## 9. Instalación paso a paso

### Requisitos previos
- **Python 3.12+**. Al instalarlo, marca *Add Python to PATH*.
- **Node.js 20+**.
- **MySQL Server 8**, y opcionalmente MySQL Workbench.
- **Git**.

### 9.1 Clonar el repositorio
```bash
git clone https://github.com/giovannisucapuca-maker/techsolutions-patrones.git
cd techsolutions-patrones
```

### 9.2 Crear la base de datos
En MySQL Workbench o en la consola de MySQL:
```sql
CREATE DATABASE IF NOT EXISTS techsolutions CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 9.3 Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # Linux / macOS
python -m pip install -r requirements.txt
copy .env.example .env            # Linux / macOS: cp .env.example .env
```

Abre `backend/.env` y escribe tu contraseña de MySQL:
```
DB_ENGINE=mysql
DB_NAME=techsolutions
DB_USER=root
DB_PASSWORD=tu_contraseña
DB_HOST=127.0.0.1
DB_PORT=3306
```
> Para una prueba rápida sin MySQL, pon `DB_ENGINE=sqlite`.

Crea las tablas y carga los datos de demostración (6 usuarios, 18 productos, 4 pasarelas y 6 pedidos de ejemplo en distintos estados):
```bash
python manage.py migrate
python manage.py cargar_demo
```

### 9.4 Frontend
```bash
cd ../frontend
npm install
```

---

## 10. Ejecución y usuarios de prueba

Se necesitan **dos terminales** abiertas al mismo tiempo:

| Terminal | Comandos | Dirección |
|---|---|---|
| 1 · Backend | `cd backend` → `.venv\Scripts\activate` → `python manage.py runserver` | http://127.0.0.1:8000 (panel `/admin`) |
| 2 · Frontend | `cd frontend` → `npm run dev` | **http://localhost:5173** ← abrir esta |

> Si MySQL no está encendido aparece el error `Can't connect to server (10061)`. En Windows, enciéndelo con `net start MySQL80` (CMD como administrador).

### Usuarios de demostración
La contraseña de todos es **`demo12345`**. En la pantalla de inicio hay botones para entrar rápido con cada uno.

| Usuario | Rol | Para probar |
|---|---|---|
| `admin` | Administrador | Usuarios, Configuración (pasarelas y precios) |
| `gerente` | Gerente | Reportes, descargas PDF/Excel, campana de alertas |
| `contador` | Contador | Reportes |
| `compras` | Compras | Inventario y alertas de stock |
| `vendedor` | Vendedor | Ventas con búsqueda por DNI, cobro, deshacer y restaurar |
| `cliente` (DNI 70000001) | Cliente | Comprar, pagar, descargar boleta, Mi perfil |

---

## 11. APIs externas

Las dos integraciones son **opcionales**. Sin sus claves, el sistema funciona igual: Mercado Pago aparece como "Falta configurar llaves" y la búsqueda de DNI usa un servicio simulado.

### Mercado Pago (pago con tarjeta)
1. En https://www.mercadopago.com.pe/developers entra a **Tus integraciones → Crear aplicación → Checkout API**.
2. Copia las **credenciales de prueba** en `backend/.env`:
   ```
   MERCADOPAGO_PUBLIC_KEY=TEST-...
   MERCADOPAGO_ACCESS_TOKEN=TEST-...
   ```
3. Tarjeta de prueba: `5031 7557 3453 0604`, CVV `123`, vencimiento `11/30`. Titular `APRO` para un pago aprobado u `OTHE` para uno rechazado.

Los datos de la tarjeta **nunca pasan por nuestro servidor**: el formulario oficial de Mercado Pago los convierte en un *token* de un solo uso.

### Consulta de DNI · RENIEC (dos proveedores intercambiables)
Hay **dos adaptadores** con la misma interfaz (`ConsultaDNI`); se elige con `DNI_PROVEEDOR` en el `.env`:

| Proveedor | Variables | Nota |
|---|---|---|
| **APIPeru** | `DNI_PROVEEDOR=apiperu` · `APIPERU_TOKEN=...` | Token en apiperu.dev → *Api Tokens*. **Es el que se usa en PythonAnywhere** (está en su lista de sitios permitidos) |
| **Decolecta** | `DNI_PROVEEDOR=decolecta` · `DECOLECTA_TOKEN=...` | Token en decolecta.com/profile |

#### Decolecta
1. Regístrate en https://decolecta.com/profile y copia tu token.
2. Agrégalo en `backend/.env`:
   ```
   DECOLECTA_TOKEN=tu_token
   ```
3. Comprueba la conexión:
   ```bash
   python manage.py shell -c "from apps.usuarios.consulta_dni import servicio_dni; print(servicio_dni().fuente)"
   ```
   Debe responder `RENIEC (Decolecta)`.

Sin token se usan estos DNI ficticios de demostración: `70000001` a `70000005`.

---

## 12. Pruebas automatizadas

```bash
cd backend
pytest
```
Resultado: **195 passed**. Con MySQL, pytest crea y borra sola una base temporal llamada `test_techsolutions`. Las APIs externas se prueban con **dobles simulados**, así que las pruebas no necesitan internet ni claves.

| Archivo | Pruebas | Qué verifica |
|---|---|---|
| `test_pagos_adapter.py` | 14 | Adaptadores, resultado uniforme, pasarela nueva sin modificar el cliente, RF2 por rol |
| `test_pagos_mercadopago.py` | 9 | Adapter sobre el SDK de Mercado Pago: traducción, monto calculado por el servidor, idempotencia, rechazo y falta de conexión |
| `test_reportes_proxy.py` | 15 | Acceso por rol, carga perezosa, caché, invalidación y auditoría |
| `test_descargas.py` | 10 | Boleta PDF, reportes en PDF y Excel, detalle de pagos, descarga protegida por el Proxy |
| `test_inventario_observer.py` | 12 | Notificación uno a muchos, suscribir y desuscribir, alerta sin duplicados, RF6 |
| `test_pedidos_command_memento_state.py` | 20 | Transiciones de estado, historial, cola de comandos, deshacer y restaurar con stock consistente, atomicidad |
| `test_pedidos_pago.py` | 10 | Pago con monto del servidor, comprobante, rechazo, doble pago, pedido ajeno |
| `test_precios_strategy.py` | 15 | Tres estrategias, cambio en tiempo de ejecución, estrategia nueva, RF10 |
| `test_catalogo_iterator.py` | 16 | Paginación, filtros, orden, colección oculta, máximo 2 consultas por página |
| `test_cliente_y_perfil.py` | 14 | Compra del cliente (solo sus pedidos), perfil y cambio de contraseña |
| `test_clientes_dni.py` | 22 | Adapters Decolecta y APIPeru, fábrica según el `.env`, Proxy con caché, registro de cliente, venta con responsable |
| `test_frontend_produccion.py` | 5 | Django entrega el build de React en producción sin atrapar la API |
| `test_gestion_usuarios.py` | 17 | Crear, editar rol, activar o desactivar, restablecer clave y reglas de seguridad |
| `test_usuarios.py` · `test_catalogo.py` · `test_auth.py` | 16 | Roles y permisos, stock mínimo, login por token |

Los casos de prueba CP01–CP12 del informe tienen pruebas con el prefijo `test_cp01_…` a `test_cp12_…`.

---

## 13. Guía de demostración

| Patrón / función | Usuario | Pasos | Resultado esperado |
|---|---|---|---|
| Iterator | `vendedor` | Catálogo → filtros → Siguiente / Anterior | Página *N de M* con productos filtrados y ordenados |
| Adapter + DNI | `vendedor` | Catálogo → agregar producto → Cliente: escribir un DNI → 🔍 | Los nombres se llenan solos (RENIEC o simulado) |
| Command + State | `vendedor` | Registrar venta → Descuento → Procesar | Cada acción queda en el historial; los botones cambian según el estado |
| Memento | `vendedor` | Pedido procesado → Deshacer o restaurar desde el historial | Vuelve a CREADO y el stock se devuelve |
| Adapter (pagos) | `cliente` | Pedido → Pagar → Plin `912345678` o Tarjeta (Mercado Pago) | Pago aprobado y boleta **B001-…** descargable |
| Observer | `compras` | Inventario → salida de 6 unidades del Monitor LG | Aviso "alerta enviada" y la campana 🔔 de Gerente y Compras se enciende |
| Proxy | `vendedor` / `gerente` | Reportes | Vendedor: acceso denegado. Gerente: "Calculado ahora" y luego "Desde caché" |
| Proxy + descargas | `gerente` | Reportes → PDF / Excel | Archivo con detalle de pagos, cliente y responsable; la descarga queda auditada |
| Strategy | `admin` | Configuración → Descuento 15 % → Guardar | El catálogo muestra los precios con 15 % menos |
| Gestión de usuarios | `admin` | Usuarios → desactivar un usuario | Ese usuario ve "Tu cuenta está desactivada" al iniciar sesión |

---

## 14. API REST

Todas las rutas, salvo el login, requieren la cabecera `Authorization: Token <token>`.

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/auth/login/` · `/api/auth/logout/` | Iniciar y cerrar sesión |
| GET / PATCH | `/api/auth/perfil/` | Ver o editar el perfil y el resumen de compras |
| POST | `/api/auth/cambiar-clave/` | Cambiar la contraseña (renueva el token) |
| GET / POST / PATCH | `/api/usuarios/` · `<id>/` · `<id>/estado/` · `<id>/clave/` | Gestión de usuarios (solo Administrador) |
| GET / POST | `/api/clientes/` · `/api/clientes/dni/<dni>/` | Buscar y registrar clientes por DNI |
| GET | `/api/catalogo/productos/?q=&categoria=&orden=&pagina=` | Catálogo paginado (Iterator) |
| GET / POST | `/api/pedidos/` | Listar o crear pedidos (el personal envía `cliente_id`) |
| POST | `/api/pedidos/<id>/procesar/` · `aplicar_descuento/` · `cancelar/` | Comandos sobre el pedido |
| POST | `/api/pedidos/<id>/pagar/` · `checkout/` | Pagar, o confirmar y pagar en un paso |
| POST | `/api/pedidos/<id>/deshacer/` · `restaurar/` | Memento |
| POST | `/api/pedidos/lote/` | Cola de comandos |
| GET | `/api/pedidos/<id>/boleta/` | Boleta en PDF |
| GET / PATCH | `/api/pagos/pasarelas/` · `<codigo>/` | Pasarelas (RF2) |
| GET | `/api/reportes/ventas/?dias=30` · `/api/reportes/inventario/` | Reportes (Proxy) |
| GET | `/api/reportes/<tipo>/exportar/?formato=pdf\|xlsx` | Descargar reporte (pasa por el Proxy) |
| GET / PATCH / POST | `/api/inventario/productos/` · `<id>/minimo/` · `<id>/movimiento/` | Inventario (Observer) |
| GET | `/api/inventario/notificaciones/` | Alertas del usuario |
| GET / PUT | `/api/precios/configuracion/` · GET `/api/precios/simular/<id>/` | Estrategia vigente y comparación |

---

## 15. Seguridad

- **Permisos en el backend:** cada ruta valida el rol; un cliente solo ve y paga sus propios pedidos.
- **El monto lo calcula el servidor:** se ignora cualquier monto enviado desde el navegador.
- **Tarjetas tokenizadas:** los datos de la tarjeta van directo a Mercado Pago; el servidor solo recibe un token.
- **Claves fuera del código:** las contraseñas y llaves están en `backend/.env`, que **no se sube a GitHub** (`.gitignore`). En el repositorio solo está `.env.example`, sin valores.
- **Contraseñas** guardadas con hash (Django), mínimo 8 caracteres; al cambiarlas o desactivar un usuario se cierran sus sesiones.
- **Siempre queda un administrador activo**, y nadie puede desactivarse ni quitarse el rol a sí mismo.
- **Datos personales (Ley 29733):** del DNI solo se guardan el número y los nombres, y solo el personal de ventas puede consultarlo.
- **Auditoría:** cada acceso a reportes, permitido o denegado, queda registrado.

---

## 16. Problemas encontrados y soluciones

| Problema | Solución |
|---|---|
| El cliente podía enviar un monto falso al pagar | El servidor calcula el monto desde el pedido e ignora el del navegador |
| Yape rechazaba pagos mayores a S/ 500 | El diálogo de pago desactiva Yape cuando el total supera su límite |
| Los reportes mostraban datos viejos por la caché | Cada pago invalida la caché del Proxy mediante señales de Django |
| Las ventas del vendedor quedaban a su propio nombre | Se separó **cliente** (a quién se vende) de **responsable** (quién vende); `cargar_demo` corrige los pedidos antiguos |
| Escribir a mano los datos del cliente causaba errores | Búsqueda por DNI con la API de Decolecta (RENIEC) y caché para no repetir consultas |
| Mercado Pago anunció que su API de Payments será descontinuada | Gracias al Adapter, solo habría que cambiar `MercadoPagoAdapter`; el resto del sistema no se toca |
| Sin internet o sin claves, las pruebas fallaban | Las APIs externas se prueban con dobles simulados y el sistema tiene modo de demostración |
| El navegador no leía el nombre de los archivos descargados | Se expuso la cabecera `Content-Disposition` en la configuración CORS |
| En PythonAnywhere gratuito la API de Decolecta está bloqueada (solo se permite una lista de sitios) | Se agregó `ApiPeruAdapter` (apiperu.dev sí está permitido) y se cambia con `DNI_PROVEEDOR`, sin tocar el resto: **Adapter** + Variaciones protegidas |
| Error `Access denied` al conectar con MySQL | La contraseña va en `backend/.env` y se reinicia el servidor después de cambiarla |

---

## 17. Control de versiones

- **Rama principal:** `main`.
- **Commits pequeños** con prefijos convencionales: `feat:` (nueva función), `fix:` (corrección), `test:` (pruebas), `style:` (diseño), `docs:` (documentación), `chore:` (mantenimiento).
- **Archivos excluidos** por `.gitignore`: `.venv/`, `node_modules/`, `.env` (credenciales), `db.sqlite3`, `__pycache__/`.
- La versión entregada lleva la etiqueta **`v1.0`**.

```bash
git log --oneline     # historial de la evolución del proyecto
```

---

## 18. Despliegue en PythonAnywhere

En producción **Django entrega todo desde una sola dirección**: `/api/...` es la API, `/admin/` el panel y cualquier otra ruta es la aplicación React ya compilada (`frontend/dist`).

1. **En tu PC:** compila React (usa `frontend/.env.production` → `VITE_API_URL=/api`) y sube el build:
   ```bash
   cd frontend && npm run build && cd ..
   git add . && git commit -m "build: frontend para produccion" && git push
   ```
2. **Consola Bash de PythonAnywhere:**
   ```bash
   git clone https://github.com/giovannisucapuca-maker/techsolutions-patrones.git
   mkvirtualenv --python=/usr/bin/python3.12 techsolutions-venv
   cd techsolutions-patrones/backend && pip install -r requirements.txt
   ```
3. **Pestaña Databases:** crea la base `techsolutions` (queda como `USUARIO$techsolutions`).
4. **Crea `backend/.env`** en el servidor con `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=USUARIO.pythonanywhere.com`, `CSRF_TRUSTED_ORIGINS=https://USUARIO.pythonanywhere.com`, `DB_HOST=USUARIO.mysql.pythonanywhere-services.com`, `DB_NAME=USUARIO$techsolutions` y las claves.
5. `python manage.py migrate && python manage.py cargar_demo && python manage.py collectstatic --noinput`
6. **Pestaña Web:** *Manual configuration* (Python 3.12), virtualenv `/home/USUARIO/.virtualenvs/techsolutions-venv`, archivo WSGI apuntando a `backend` y `config.settings`, archivos estáticos `/static/` → `backend/staticfiles` y `/assets/` → `frontend/dist/assets`, **Force HTTPS** y **Reload**.

**Para actualizar:** en tu PC `npm run build` + `git push`; en PythonAnywhere `git pull`, `migrate`, `collectstatic` y **Reload**.

---

*Proyecto académico · Escuela de Tecnología Zegel · 2026. Los comprobantes generados son de demostración y no tienen valor tributario.*
