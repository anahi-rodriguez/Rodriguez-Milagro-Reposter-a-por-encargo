# 🧁 Dulce Encargo — Repostería por encargo

Sistema web para gestionar los pedidos personalizados de una repostería: clientes, productos, recetas, control de inventario de ingredientes, entregas, reportes y respaldos.

**Estudiante:** Milagro Anahi Rodriguez Rodriguez
**Asignatura:** Programación III (IS-151) · Ing. Elias Emilio Flores Domínguez, MSc.
**Período:** IV PAC 2026

---

## Problema que resuelve

Una repostería recibe pedidos de pasteles por mensaje y a veces olvida una entrega. El sistema registra cada pedido con su anticipo y fecha de entrega, y controla que haya ingredientes suficientes antes de confirmarlo.

## Reglas de negocio

- El pedido requiere al menos **50 % de anticipo**.
- La fecha de entrega respeta el **tiempo de preparación de cada producto** (se usa el del producto que más tarda en el pedido).
- **No se confirma** un pedido si faltan ingredientes. Al confirmarlo, los ingredientes se descuentan del inventario.

## Tecnologías

Python · FastAPI · SQLite · Pydantic · JWT (PyJWT) · bcrypt · pytest · HTML, CSS y JavaScript · Visual Studio Code · Git y GitHub.

---

## Funcionalidades

- CRUD de clientes, productos, ingredientes, recetas y pedidos.
- Validación de reglas de negocio (anticipo, fecha de entrega según el tiempo de preparación de cada producto, inventario).
- **Retos:** consulta de entregas por fecha e ingredientes necesarios por pedido.
- Inicio de sesión con **token JWT** y contraseñas cifradas.
- **Roles y permisos:** administrador y empleado.
- **Dashboard web** con resumen del negocio, búsqueda, formularios y ventanas de confirmación antes de eliminar.
- **Reporte de ventas** con colecciones (`Counter` y `defaultdict`).
- **Exportación a CSV** de los pedidos.
- **Respaldo automático** de la base de datos en un hilo en segundo plano (`threading`), conservando los 5 más recientes.
- Pruebas automáticas con pytest.

## Capturas

| Inicio | Pedidos |
|---|---|
| ![Inicio](docs/captura_inicio.png) | ![Pedidos](docs/captura_pedidos.png) |

| Detalle de un pedido | Confirmación antes de eliminar |
|---|---|
| ![Detalle](docs/captura_detalle.png) | ![Confirmación](docs/captura_confirmacion.png) |

---

## Base de datos

7 tablas: `clientes`, `productos`, `ingredientes`, `receta`, `pedidos`, `detalle_pedido` y `usuarios`, con llaves foráneas y restricciones `CHECK`.

- [Diagrama ER](docs/diagrama_er.png)
- [Diagrama UML de clases](docs/diagrama_uml.png)

Los archivos editables están en `docs/` (formato draw.io).

## Arquitectura en capas

| Capa | Carpeta / archivo | Responsabilidad |
|---|---|---|
| Presentación | `static/` | Dashboard HTML, CSS y JavaScript |
| API | `routers/`, `esquemas.py` | Endpoints y validación de datos |
| Seguridad | `seguridad.py` | Login, token JWT y control de roles |
| Lógica de negocio | `modelos/`, `servicios/` | Reglas, inventario, reportes, CSV y respaldos |
| Acceso a datos | `repositorios/` | Patrón Repository con herencia (`RepositorioBase`) |
| Conexión | `database.py` | Conexión a SQLite con llaves foráneas activadas |

Flujo de una petición: `routers → modelos/servicios → repositorios → database.py`.

## Roles y permisos

| Acción | Administrador | Empleado |
|---|:---:|:---:|
| Ver clientes, pedidos, productos e ingredientes | ✔ | ✔ |
| Crear, editar y confirmar pedidos | ✔ | ✔ |
| Crear y editar clientes | ✔ | ✔ |
| Eliminar clientes y pedidos | ✔ | ✘ |
| Crear, editar y eliminar productos, ingredientes y recetas | ✔ | ✘ |
| Reportes, exportar CSV y respaldos | ✔ | ✘ |

Los permisos se verifican **en el servidor** (respuesta `403` si el rol no alcanza). El dashboard además oculta los botones que el rol no puede usar.

## Endpoints principales

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/auth/login` | Inicia sesión y devuelve el token |
| GET / POST / PUT / DELETE | `/clientes/` | CRUD de clientes |
| GET / POST / PUT / DELETE | `/productos/` | CRUD de productos (`?buscar=`, `?tipo=`) |
| GET / POST / PUT / DELETE | `/ingredientes/` | CRUD de ingredientes (`/sin-existencia`) |
| GET / POST / PUT / DELETE | `/receta/` | Recetas (`/receta/producto/{id}`) |
| GET / POST / PUT / DELETE | `/pedidos/` | CRUD de pedidos (`?estado=`) |
| GET | `/pedidos/{id}/ingredientes` | **Reto:** ingredientes necesarios y si alcanzan |
| PUT | `/pedidos/{id}/confirmar` | Confirma el pedido y descuenta el inventario |
| GET | `/entregas/?fecha=AAAA-MM-DD` | **Reto:** entregas de un día |
| GET | `/reportes/ventas` | Reporte con colecciones (solo admin) |
| GET | `/reportes/pedidos/csv` | Exporta pedidos a CSV (solo admin) |
| GET / POST | `/respaldos/` | Lista y crea respaldos (solo admin) |

La documentación interactiva está en `/docs`.

---

## Cómo ejecutar

**1. Crear y activar el entorno virtual e instalar las dependencias**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si PowerShell bloquea la activación:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**2. Crear la base de datos con datos de prueba**

```powershell
python -c "import sqlite3; c=sqlite3.connect('reposteria.db'); c.executescript(open('crear_bd.sql', encoding='utf-8').read())"
```

> ⚠️ Este script borra y vuelve a crear las tablas. No lo ejecutes sobre una base con datos reales.

**3. Crear el usuario administrador**

```powershell
python crear_admin.py
```

Para crear otros usuarios (por ejemplo, un empleado):

```powershell
python crear_usuario.py
```

**4. Iniciar la aplicación**

```powershell
uvicorn main:app --reload
```

- Dashboard: http://127.0.0.1:8000/app/
- Documentación de la API: http://127.0.0.1:8000/docs

**5. Ejecutar las pruebas**

```powershell
python -m pytest -v
```

Resultado esperado: `19 passed`.

---

## Estructura del proyecto

```
├── main.py                 # Aplicación FastAPI y registro de routers
├── database.py             # Conexión a SQLite
├── esquemas.py             # Modelos Pydantic (entrada y salida)
├── seguridad.py            # JWT, bcrypt y control de roles
├── crear_bd.sql            # Tablas y datos de prueba
├── crear_admin.py          # Crea el administrador
├── crear_usuario.py        # Crea usuarios con rol
├── requirements.txt
├── routers/                # Endpoints por recurso
├── modelos/                # Clases de negocio (Pedido)
├── servicios/              # Inventario, reportes, CSV y respaldos
├── repositorios/           # Acceso a datos (Repository)
├── static/                 # Dashboard (HTML, CSS, JS)
├── tests/                  # Pruebas con pytest
└── docs/                   # Diagramas y capturas
```

## Seguridad

- Contraseñas cifradas con **bcrypt**.
- Autenticación con **token JWT** (expira a los 60 minutos).
- Autorización por rol verificada en el backend.
- Consultas SQL parametrizadas (previene inyección SQL).
- El dashboard usa `textContent` para evitar XSS.
- La clave secreta se puede definir con la variable de entorno `CLAVE_SECRETA`.

---

## Avance

- [x] Diseño: repositorio, diagrama ER, UML y `crear_bd.sql`
- [x] Avance 1: capas y CRUD de 2 tablas
- [x] Proyecto 2: CRUD completo, reglas de negocio, login y pruebas
- [x] Avance 2: dashboard
- [x] Avance 3: reportes con colecciones, CSV y respaldo en hilo
- [ ] Proyecto final y defensa