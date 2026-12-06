import os
import sqlite3

import pytest
from fastapi.testclient import TestClient

# Esta clave es solo para las pruebas; nunca usarla en un despliegue.
os.environ["CLAVE_SECRETA"] = "pytest-only-not-for-production-test-key-32-bytes"

import database
from main import app
from migraciones.v20261201_01_usuarios_cliente import migrate_database
from seguridad import encriptar_password

ESQUEMA_PRUEBAS = """
PRAGMA foreign_keys=ON;
CREATE TABLE clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    telefono TEXT NOT NULL,
    correo TEXT UNIQUE,
    direccion TEXT
);
CREATE TABLE ingredientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    unidad TEXT NOT NULL,
    existencia REAL NOT NULL CHECK (existencia >= 0)
);
CREATE TABLE productos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    tipo TEXT NOT NULL CHECK (tipo IN ('pastel','cupcake','galleta','postre','otro')),
    precio_base REAL NOT NULL CHECK (precio_base > 0),
    dias_preparacion INTEGER NOT NULL DEFAULT 2
        CHECK (dias_preparacion BETWEEN 1 AND 30)
);
CREATE TABLE receta (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    producto_id INTEGER NOT NULL,
    ingrediente_id INTEGER NOT NULL,
    cantidad REAL NOT NULL CHECK (cantidad > 0),
    UNIQUE (producto_id, ingrediente_id),
    FOREIGN KEY (producto_id) REFERENCES productos(id),
    FOREIGN KEY (ingrediente_id) REFERENCES ingredientes(id)
);
CREATE TABLE pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL,
    fecha_pedido TEXT NOT NULL,
    fecha_entrega TEXT NOT NULL,
    direccion TEXT NOT NULL,
    anticipo REAL NOT NULL CHECK (anticipo > 0),
    total REAL NOT NULL CHECK (total > 0),
    estado TEXT NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente','confirmado','en_preparacion','entregado','cancelado')),
    FOREIGN KEY (cliente_id) REFERENCES clientes(id)
);
CREATE TABLE detalle_pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER NOT NULL,
    producto_id INTEGER NOT NULL,
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unitario REAL NOT NULL CHECK (precio_unitario >= 0),
    personalizacion TEXT,
    FOREIGN KEY (pedido_id) REFERENCES pedidos(id),
    FOREIGN KEY (producto_id) REFERENCES productos(id)
);
CREATE TABLE usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    rol TEXT NOT NULL CHECK (rol IN ('admin','empleado')),
    activo INTEGER NOT NULL DEFAULT 1
);
"""

PRODUCTOS_PRUEBA = [
    ("Pastel de chocolate", "pastel", 450, 2),
    ("Pastel de vainilla", "pastel", 400, 2),
    ("Pastel tres leches", "pastel", 500, 2),
    ("Pastel de zanahoria", "pastel", 480, 2),
    ("Cheesecake de fresa", "postre", 550, 2),
    ("Cupcakes de vainilla (docena)", "cupcake", 300, 1),
    ("Cupcakes de chocolate (docena)", "cupcake", 320, 1),
    ("Galletas decoradas (docena)", "galleta", 250, 1),
    ("Brownies (caja de 12)", "postre", 280, 2),
    ("Pastel de boda (3 pisos)", "pastel", 2500, 7),
]

PEDIDOS_PRUEBA = [
    (1, "2026-10-20", "2026-10-25", "Direccion 1", 400, 750, "entregado"),
    (2, "2026-10-22", "2026-10-26", "Direccion 2", 250, 500, "entregado"),
    (3, "2026-10-25", "2026-10-30", "Direccion 3", 1500, 2500, "confirmado"),
    (4, "2026-10-26", "2026-10-29", "Direccion 4", 325, 650, "confirmado"),
    (5, "2026-10-27", "2026-11-01", "Direccion 5", 300, 550, "pendiente"),
    (6, "2026-10-27", "2026-10-30", "Direccion 6", 320, 640, "pendiente"),
    (7, "2026-10-24", "2026-10-28", "Direccion 7", 400, 760, "en_preparacion"),
    (8, "2026-10-27", "2026-11-05", "Direccion 8", 600, 1010, "pendiente"),
    (9, "2026-10-15", "2026-10-20", "Direccion 9", 300, 550, "cancelado"),
    (10, "2026-10-27", "2026-11-10", "Direccion 10", 500, 1000, "pendiente"),
]

DETALLES_PRUEBA = [
    (1, 1, 1, 450, "Mensaje"),
    (1, 6, 1, 300, None),
    (2, 3, 1, 500, "Decoracion"),
    (3, 10, 1, 2500, "Boda"),
    (4, 2, 1, 400, "Decoracion"),
    (4, 8, 1, 250, "Logo"),
    (5, 5, 1, 550, None),
    (6, 7, 2, 320, "Chispas"),
    (7, 4, 1, 480, None),
    (7, 9, 1, 280, None),
    (8, 1, 1, 450, "Graduacion"),
    (8, 9, 2, 280, None),
    (9, 6, 1, 300, None),
    (9, 8, 1, 250, "Unicornio"),
    (10, 3, 2, 500, "Personalizado"),
]

RECETAS_PRUEBA = [
    (1, 1, .5), (1, 2, .4), (1, 3, 4), (1, 4, .25), (1, 6, .3),
    (5, 10, .8), (5, 11, .5), (5, 2, .2), (5, 3, 3),
]


@pytest.fixture()
def cliente(tmp_path, monkeypatch):
    """Cliente de pruebas con SQLite temporal."""
    ruta = tmp_path / "prueba.db"
    monkeypatch.setattr(database, "RUTA_BD", ruta)

    conexion = sqlite3.connect(ruta)
    conexion.executescript(ESQUEMA_PRUEBAS)
    clientes = [
        (
            f"Cliente {i}",
            f"9000-{i:04d}",
            "ana.martinez@gmail.com" if i == 1 else f"cliente{i}@example.test",
            f"Direccion {i}",
        )
        for i in range(1, 11)
    ]
    conexion.executemany(
        "INSERT INTO clientes (nombre,telefono,correo,direccion) VALUES (?,?,?,?)",
        clientes,
    )
    conexion.executemany(
        "INSERT INTO ingredientes (nombre,unidad,existencia) VALUES (?,?,?)",
        [
            ("Harina", "kg", 50), ("Azucar", "kg", 40), ("Huevos", "unidad", 120),
            ("Mantequilla", "kg", 15), ("Leche", "litro", 30),
            ("Chocolate", "kg", 10), ("Vainilla", "ml", 500),
            ("Polvo de hornear", "g", 800), ("Crema", "litro", 12),
            ("Queso crema", "kg", 8), ("Fresas", "kg", 6),
            ("Colorante", "ml", 300),
        ],
    )
    conexion.executemany(
        "INSERT INTO productos (nombre,tipo,precio_base,dias_preparacion) VALUES (?,?,?,?)",
        PRODUCTOS_PRUEBA,
    )
    conexion.executemany(
        "INSERT INTO receta (producto_id,ingrediente_id,cantidad) VALUES (?,?,?)",
        RECETAS_PRUEBA,
    )
    conexion.executemany(
        """INSERT INTO pedidos
           (cliente_id,fecha_pedido,fecha_entrega,direccion,anticipo,total,estado)
           VALUES (?,?,?,?,?,?,?)""",
        PEDIDOS_PRUEBA,
    )
    conexion.executemany(
        """INSERT INTO detalle_pedido
           (pedido_id,producto_id,cantidad,precio_unitario,personalizacion)
           VALUES (?,?,?,?,?)""",
        DETALLES_PRUEBA,
    )
    conexion.execute(
        "INSERT INTO usuarios (username,password_hash,rol,activo) VALUES (?,?,?,1)",
        ("tester", encriptar_password("clave123"), "admin"),
    )
    conexion.commit()
    conexion.close()

    # Migra exclusivamente esta base temporal de prueba.
    migrate_database(ruta)
    return TestClient(app)


@pytest.fixture()
def api(cliente):
    """Cliente de pruebas que ya hizo login."""
    respuesta = cliente.post(
        "/auth/login", data={"username": "tester", "password": "clave123"}
    )
    token = respuesta.json()["access_token"]
    cliente.headers.update({"Authorization": f"Bearer {token}"})
    return cliente
