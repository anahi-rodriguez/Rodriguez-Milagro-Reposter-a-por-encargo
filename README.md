# 🧁 Dulce Encargo — Repostería por encargo

Sistema web para gestionar los pedidos personalizados de una repostería. Integra un panel administrativo y una tienda virtual para clientes, permitiendo administrar productos, clientes, recetas, ingredientes, inventario, pedidos, entregas, reportes y respaldos.

**Estudiante:** Milagro Anahi Rodriguez Rodriguez

**Asignatura:** Programación III (IS-151) · Ing. Elias Emilio Flores Domínguez, MSc.
**Período:** IV PAC 2026

---

## Problema que resuelve

Una repostería recibe pedidos personalizados por diferentes medios y necesita organizar sus clientes, productos, ingredientes y fechas de entrega. La falta de control puede provocar olvidos, errores en los pedidos y problemas de disponibilidad de ingredientes.

Dulce Encargo centraliza esta información en un sistema web que permite gestionar el negocio desde un panel administrativo y recibir pedidos mediante una tienda virtual.

## Reglas de negocio

- El pedido requiere un anticipo mínimo del **50 %** del total.
- La fecha de entrega debe respetar el tiempo de preparación de los productos. Para pedidos con varios productos se considera el que requiere más días de preparación.
- El sistema calcula una fecha recomendada para iniciar la preparación.
- No se confirma un pedido si faltan ingredientes.
- Al confirmar el pedido desde el proceso administrativo, se descuentan los ingredientes correspondientes del inventario.
- Los pedidos realizados desde la tienda virtual quedan pendientes de revisión por parte del personal.
- Los precios y el anticipo se validan desde el servidor.

## Tecnologías

Python · FastAPI · SQLite · Pydantic · JWT (PyJWT) · bcrypt · pytest · HTML5 · CSS3 · JavaScript · Visual Studio Code · Git y GitHub.

---

## Funcionalidades

### Panel administrativo

- CRUD de clientes, productos, ingredientes, recetas y pedidos.
- Validación de reglas de negocio: anticipo, fechas de entrega e inventario.
- Consulta de entregas por fecha e ingredientes necesarios por pedido.
- Dashboard web con resumen del negocio, búsqueda, formularios y ventanas de confirmación.
- Reporte de ventas con colecciones (`Counter` y `defaultdict`).
- Exportación de pedidos a CSV.
- Generación de respaldos de la base de datos.
- Avisos de pedidos pendientes de revisión.
- Consulta de fechas recomendadas de inicio de preparación.

### Tienda virtual para clientes

- Catálogo de productos disponibles.
- Consulta de información y precios de los productos.
- Registro de nuevas cuentas de clientes.
- Inicio y cierre de sesión.
- Carrito de compras.
- Confirmación y registro de pedidos.
- Consulta del perfil del cliente.
- Historial de pedidos personales.
- Consulta del estado de los pedidos.

### Seguridad y usuarios

- Inicio de sesión con **token JWT**.
- Contraseñas protegidas mediante bcrypt.
- Roles y permisos: administrador, empleado y cliente.
- Validación de acceso a las rutas según el rol del usuario.
- Protección de los pedidos para que cada cliente consulte únicamente los suyos.

---

## Capturas

### Funcionalidades generales

| Inicio | Pedidos |
|---|---|
| ![Inicio](docs/capturas/captura_inicio.png) | ![Pedidos](docs/capturas/captura_pedidos.png) |

| Detalle de un pedido | Confirmación antes de eliminar |
|---|---|
| ![Detalle](docs/capturas/captura_detalle.png) | ![Confirmación](docs/capturas/captura_confirmacion.png) |

### Vistas según el rol

**Administrador**

![Panel de administrador](docs/capturas/administrador.png)

**Empleado**

![Panel de empleado](docs/capturas/empleado.png)

**Cliente**

![Tienda del cliente](docs/capturas/cliente.png)

---
---
## Base de datos

La base de datos utiliza SQLite y contiene siete tablas principales:

`clientes`, `productos`, `ingredientes`, `receta`, `pedidos`, `detalle_pedido` y `usuarios`.

Se utilizan llaves foráneas y restricciones `CHECK` para mantener la integridad de los datos.

- [Diagrama ER](docs/diagrama_er.png)
- [Diagrama UML de clases](docs/diagrama_uml.png)

Los archivos editables de los diagramas se encuentran en `docs/` en formato draw.io.

## Arquitectura en capas

| Capa | Carpeta / archivo | Responsabilidad |
|---|---|---|
| Presentación | `static/` | Dashboard administrativo y tienda virtual mediante HTML, CSS y JavaScript |
| API | `routers/`, `esquemas.py` | Endpoints y validación de datos |
| Seguridad | `seguridad.py` | Autenticación JWT y control de roles |
| Lógica de negocio | `modelos/`, `servicios/` | Reglas de negocio, inventario, reportes, CSV y respaldos |
| Acceso a datos | `repositorios/` | Patrón Repository y acceso a la base de datos |
| Conexión | `database.py` | Conexión a SQLite con llaves foráneas activadas |

Flujo de una petición: `routers → modelos/servicios → repositorios → database.py`.

## Roles y permisos

| Acción | Administrador | Empleado | Cliente |
|---|:---:|:---:|:---:|
| Consultar información administrativa | ✔ | ✔ | ✘ |
| Gestionar productos, ingredientes y recetas | ✔ | ✘ | ✘ |
| Gestionar clientes desde el panel | ✔ | ✔ | ✘ |
| Consultar y gestionar pedidos administrativos | ✔ | ✔ | ✘ |
| Confirmar pedidos | ✔ | ✔ | ✘ |
| Eliminar clientes y pedidos | ✔ | ✘ | ✘ |
| Reportes, CSV y respaldos | ✔ | ✘ | ✘ |
| Consultar catálogo de la tienda | — | — | ✔ |
| Gestionar perfil personal | — | — | ✔ |
| Crear y consultar pedidos propios | — | — | ✔ |

Los permisos se verifican en el servidor. El sistema utiliza respuestas HTTP como `401` y `403` cuando corresponde.

---

## Endpoints principales

### Administración

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/auth/login` | Inicia sesión |
| GET / POST / PUT / DELETE | `/clientes/` | CRUD de clientes |
| GET / POST / PUT / DELETE | `/productos/` | CRUD de productos |
| GET / POST / PUT / DELETE | `/ingredientes/` | CRUD de ingredientes |
| GET / POST / PUT / DELETE | `/receta/` | Gestión de recetas |
| GET / POST / PUT / DELETE | `/pedidos/` | Gestión administrativa de pedidos |
| GET | `/pedidos/{id}/ingredientes` | Consulta ingredientes necesarios |
| PUT | `/pedidos/{id}/confirmar` | Confirma el pedido y descuenta inventario |
| GET | `/entregas/?fecha=AAAA-MM-DD` | Consulta entregas por fecha |
| GET | `/reportes/ventas` | Reporte de ventas |
| GET | `/reportes/pedidos/csv` | Exportación de pedidos a CSV |
| GET / POST | `/respaldos/` | Consulta y creación de respaldos |

### Tienda virtual y clientes

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/catalogo/productos` | Consulta el catálogo |
| GET | `/catalogo/productos/{id}` | Consulta el detalle de un producto |
| POST | `/auth/registro` | Registra una cuenta de cliente |
| POST | `/auth/login` | Inicia sesión |
| GET | `/auth/me` | Consulta el usuario autenticado |
| GET | `/clientes/me` | Consulta el perfil del cliente |
| GET / POST | `/clientes/me/pedidos/` | Consulta y registra pedidos propios |
| GET | `/clientes/me/pedidos/{id}` | Consulta el detalle de un pedido propio |

La documentación interactiva de la API está disponible en `/docs`.

---

## Anticipos y métodos de pago

El sistema calcula un anticipo mínimo del 50 % del total del pedido y determina el saldo pendiente.

Actualmente no cuenta con una pasarela de pago ni con procesamiento electrónico de transacciones. La selección y confirmación de métodos como efectivo, transferencia bancaria o tarjeta no están implementadas.

La integración de métodos de pago y el registro de transacciones quedan como mejoras futuras.

---

## Cómo ejecutar

### 1. Crear y activar el entorno virtual e instalar dependencias

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si PowerShell bloquea la activación:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 2. Configurar la clave secreta

Configurar la variable de entorno `CLAVE_SECRETA` con una clave segura de al menos 32 bytes, siguiendo la configuración del proyecto.

No publicar el archivo `.env` ni compartir el valor de la clave secreta.

### 3. Base de datos

El proyecto utiliza SQLite mediante `database.py`.

Si se necesita crear la base de datos desde cero, se puede utilizar el script `crear_bd.sql` cuando corresponda.

**Advertencia:** el script de creación puede borrar y volver a crear las tablas. No ejecutarlo sobre una base de datos que contenga información que se desea conservar.

### 4. Crear usuarios administrativos

Si se inicia una instalación nueva, se pueden utilizar los scripts de creación de usuarios disponibles en el proyecto:

```powershell
python crear_admin.py
```

Para crear otros usuarios, cuando corresponda:

```powershell
python crear_usuario.py
```

### 5. Iniciar la aplicación

```powershell
python -m uvicorn main:app --reload
```

### 6. Acceso al sistema

- **Dashboard administrativo:** http://127.0.0.1:8000/app/
- **Tienda virtual:** http://127.0.0.1:8000/tienda
- **Documentación de la API:** http://127.0.0.1:8000/docs

### 7. Ejecutar las pruebas

```powershell
python -m pytest -q
```

Último resultado de verificación:

**131 pruebas aprobadas, 0 fallidas.**

---

## Estructura del proyecto

```text
├── main.py
├── database.py
├── esquemas.py
├── seguridad.py
├── crear_bd.sql
├── crear_admin.py
├── crear_usuario.py
├── requirements.txt
│
├── routers/
│   ├── catalogo.py
│   ├── pedidos.py
│   ├── pedidos_cliente.py
│   └── estados.py
│
├── modelos/
├── servicios/
├── repositorios/
│
├── static/
│   ├── index.html
│   ├── tienda.html
│   ├── estilos.css
│   ├── tienda.css
│   ├── app.js
│   ├── inicio.js
│   ├── pedidos.js
│   ├── tienda.js
│   └── tienda-auth.js
│
├── tests/
└── docs/
```

## Seguridad

- Contraseñas protegidas mediante **bcrypt**.
- Autenticación mediante tokens JWT.
- Autorización por roles verificada en el backend.
- Consultas SQL parametrizadas.
- Uso de `textContent` para mostrar contenido dinámico en el dashboard.
- Clave secreta configurada mediante la variable de entorno `CLAVE_SECRETA`.
- Protección de rutas administrativas y de los datos personales de los clientes.

---

## Avance del proyecto

- [x] Diseño: repositorio, diagrama ER, UML y `crear_bd.sql`.
- [x] Avance 1: capas y CRUD de dos tablas.
- [x] Proyecto 2: CRUD completo, reglas de negocio, login y pruebas.
- [x] Avance 2: dashboard administrativo.
- [x] Avance 3: reportes con colecciones, CSV y respaldos.
- [x] Proyecto final: tienda virtual para clientes.
- [x] Registro, autenticación y gestión de pedidos de clientes.
- [x] Historial personal de pedidos.
- [x] Fechas recomendadas de inicio de preparación.
- [x] Pruebas automatizadas del sistema.

---

**Dulce Encargo — Repostería hecha con cariño.**