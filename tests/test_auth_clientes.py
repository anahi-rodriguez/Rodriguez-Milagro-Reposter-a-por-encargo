import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
import jwt

import database
import seguridad
from repositorios.usuario_repositorio import (
    EsquemaClienteNoMigrado,
    UsuarioRepositorio,
)


def registro(**changes):
    data = {
        "nombre": "Cliente de Prueba",
        "telefono": "9999-1234",
        "correo": "cliente.nuevo@example.com",
        "direccion": "Colonia Central",
        "username": "cliente_nuevo",
        "password": "DulceClave2026!",
        "confirmar_password": "DulceClave2026!",
    }
    data.update(changes)
    return data


def autenticar_cliente(cliente, datos=None):
    datos = datos or registro()
    creado = cliente.post("/auth/registro", json=datos)
    assert creado.status_code == 201
    acceso = cliente.post(
        "/auth/login",
        data={
            "username": datos["username"],
            "password": datos["password"],
        },
    )
    assert acceso.status_code == 200
    return creado.json(), {"Authorization": "Bearer " + acceso.json()["access_token"]}


def conteos():
    conexion = database.obtener_conexion()
    try:
        return (
            conexion.execute("SELECT COUNT(*) FROM clientes").fetchone()[0],
            conexion.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0],
        )
    finally:
        conexion.close()


def test_registro_crea_cliente_usuario_y_vinculo_en_una_respuesta(cliente):
    respuesta = cliente.post("/auth/registro", json=registro())
    assert respuesta.status_code == 201
    salida = respuesta.json()
    assert salida["rol"] == "cliente"
    assert salida["cliente_id"] == salida["cliente"]["id"]
    assert salida["cliente"]["correo"] == "cliente.nuevo@example.com"


def test_registro_guarda_hash_bcrypt_no_password_plano(cliente):
    respuesta = cliente.post("/auth/registro", json=registro())
    assert respuesta.status_code == 201
    conexion = database.obtener_conexion()
    try:
        usuario = conexion.execute(
            "SELECT password_hash FROM usuarios WHERE username=?",
            ("cliente_nuevo",),
        ).fetchone()
        assert usuario["password_hash"] != "DulceClave2026!"
        assert usuario["password_hash"].startswith("$2")
    finally:
        conexion.close()


def test_usuario_y_ficha_se_crean_en_la_misma_transaccion(cliente):
    before = conteos()
    respuesta = cliente.post("/auth/registro", json=registro())
    assert respuesta.status_code == 201
    after = conteos()
    assert after == (before[0] + 1, before[1] + 1)


def test_rechaza_username_duplicado(cliente):
    respuesta = cliente.post("/auth/registro", json=registro(username="tester"))
    assert respuesta.status_code == 409
    assert conteos() == (10, 1)


def test_rechaza_correo_duplicado_sin_distinguir_mayusculas(cliente):
    respuesta = cliente.post(
        "/auth/registro",
        json=registro(correo="ANA.MARTINEZ@GMAIL.COM"),
    )
    assert respuesta.status_code == 409
    assert conteos() == (10, 1)


@pytest.mark.parametrize(
    "changes, expected_status",
    [
        ({"confirmar_password": "OtraClave2026!"}, 400),
        ({"password": ""}, 422),
        ({"password": "corta"}, 400),
        ({"password": "ñ" * 37, "confirmar_password": "ñ" * 37}, 400),
    ],
)
def test_rechaza_contrasenas_invalidas_sin_crear_registros(
    cliente, changes, expected_status
):
    respuesta = cliente.post("/auth/registro", json=registro(**changes))
    assert respuesta.status_code == expected_status
    assert conteos() == (10, 1)


def test_rechaza_correo_invalido(cliente):
    respuesta = cliente.post("/auth/registro", json=registro(correo="no-es-correo"))
    assert respuesta.status_code == 422
    assert conteos() == (10, 1)


@pytest.mark.parametrize("rol", ["admin", "empleado"])
def test_registro_publico_no_permite_elegir_rol(cliente, rol):
    respuesta = cliente.post("/auth/registro", json=registro(rol=rol))
    assert respuesta.status_code == 422
    assert conteos() == (10, 1)


def test_cliente_inicia_sesion_y_consulta_me_sin_secretos(cliente):
    creado, headers = autenticar_cliente(cliente)
    respuesta = cliente.get("/auth/me", headers=headers)
    assert respuesta.status_code == 200
    salida = respuesta.json()
    assert salida["username"] == "cliente_nuevo"
    assert salida["rol"] == "cliente"
    assert salida["cliente_id"] == creado["cliente_id"]
    assert salida["cliente"]["id"] == creado["cliente_id"]
    assert "password" not in salida
    assert "password_hash" not in salida
    assert "secret" not in salida


def test_cuenta_antigua_admin_y_empleado_pueden_iniciar_sesion(cliente):
    admin = cliente.post(
        "/auth/login", data={"username": "tester", "password": "clave123"}
    )
    assert admin.status_code == 200

    from repositorios.usuario_repositorio import UsuarioRepositorio
    from seguridad import encriptar_password

    UsuarioRepositorio().crear({
        "username": "empleado_prueba",
        "password_hash": encriptar_password("clave123"),
        "rol": "empleado",
        "activo": 1,
    })
    empleado = cliente.post(
        "/auth/login",
        data={"username": "empleado_prueba", "password": "clave123"},
    )
    assert empleado.status_code == 200


def test_cliente_solo_consulta_y_actualiza_su_ficha(cliente):
    first, headers = autenticar_cliente(cliente)
    second, _ = autenticar_cliente(
        cliente,
        registro(
            nombre="Otra Persona",
            username="otra_cliente",
            correo="otra@example.com",
        ),
    )

    own = cliente.get("/clientes/me", headers=headers)
    assert own.status_code == 200
    assert own.json()["id"] == first["cliente_id"]

    private = cliente.get(
        f"/clientes/{second['cliente_id']}", headers=headers
    )
    assert private.status_code == 403

    updated = cliente.put(
        "/clientes/me",
        headers=headers,
        json={
            "nombre": "Nombre Actualizado",
            "telefono": "8888-0000",
            "correo": "actualizado@example.com",
            "direccion": "Nueva direccion",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["id"] == first["cliente_id"]
    assert updated.json()["nombre"] == "Nombre Actualizado"

    other = cliente.get(
        f"/clientes/{second['cliente_id']}",
        headers={"Authorization": "Bearer " + cliente.post(
            "/auth/login",
            data={"username": "otra_cliente", "password": "DulceClave2026!"},
        ).json()["access_token"]},
    )
    assert other.status_code == 403


def test_cliente_no_accede_a_rutas_internas(cliente):
    _, headers = autenticar_cliente(cliente)
    requests = [
        cliente.get("/clientes/", headers=headers),
        cliente.post("/clientes/", headers=headers, json={
            "nombre": "Intruso", "telefono": "1"
        }),
        cliente.get("/pedidos/", headers=headers),
        cliente.get("/productos/", headers=headers),
        cliente.get("/ingredientes/", headers=headers),
        cliente.get("/receta/", headers=headers),
        cliente.get("/entregas/", headers=headers),
        cliente.get("/reportes/ventas", headers=headers),
        cliente.get("/respaldos/", headers=headers),
    ]
    assert all(response.status_code == 403 for response in requests)


@pytest.mark.parametrize("tabla", ["clientes", "usuarios"])
def test_registro_revierte_ambas_inserciones_si_falla_cualquier_entidad(
    cliente, tabla
):
    conexion = database.obtener_conexion()
    try:
        conexion.execute(
            f"""CREATE TRIGGER falla_insercion
                BEFORE INSERT ON {tabla}
                BEGIN SELECT RAISE(ABORT, 'fallo de prueba'); END"""
        )
        conexion.commit()
    finally:
        conexion.close()

    before = conteos()
    with pytest.raises(sqlite3.IntegrityError, match="fallo de prueba"):
        cliente.post("/auth/registro", json=registro())
    assert conteos() == before


def test_cliente_no_puede_usar_me_sin_autenticacion(cliente):
    assert cliente.get("/auth/me").status_code == 401
    assert cliente.get("/clientes/me").status_code == 401


def test_credenciales_incorrectas_siguen_rechazandose(cliente):
    respuesta = cliente.post(
        "/auth/login", data={"username": "tester", "password": "incorrecta"}
    )
    assert respuesta.status_code == 401


def test_errores_de_registro_no_revelan_si_username_o_correo_existe(cliente):
    por_usuario = cliente.post("/auth/registro", json=registro(username="tester"))
    por_correo = cliente.post(
        "/auth/registro", json=registro(correo="ANA.MARTINEZ@GMAIL.COM")
    )
    assert por_usuario.status_code == por_correo.status_code == 409
    assert por_usuario.json() == por_correo.json()
    assert "tester" not in por_usuario.text
    assert "correo" not in por_usuario.text.lower()
    assert conteos() == (10, 1)


def test_registro_no_acepta_cliente_id_ni_campos_de_rol(cliente):
    for campo, valor in (("cliente_id", 1), ("rol", "admin")):
        datos = registro(**{campo: valor})
        respuesta = cliente.post("/auth/registro", json=datos)
        assert respuesta.status_code == 422
    assert conteos() == (10, 1)


def test_actualizar_perfil_ignora_cliente_id_y_rol(cliente):
    creado, headers = autenticar_cliente(cliente)
    respuesta = cliente.put(
        "/clientes/me",
        headers=headers,
        json={
            "nombre": "Nombre Seguro",
            "telefono": "9999-1234",
            "correo": "seguro@example.com",
            "direccion": "Direccion nueva",
            "cliente_id": 2,
            "rol": "admin",
        },
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == creado["cliente_id"]
    actual = cliente.get("/auth/me", headers=headers).json()
    assert actual["rol"] == "cliente"
    assert actual["cliente_id"] == creado["cliente_id"]


def test_cliente_sin_ficha_vinculada_recibe_conflicto(cliente):
    from seguridad import encriptar_password

    UsuarioRepositorio().crear(
        {
            "username": "sin_ficha",
            "password_hash": encriptar_password("clave123"),
            "rol": "cliente",
            "activo": 1,
        }
    )
    login = cliente.post(
        "/auth/login", data={"username": "sin_ficha", "password": "clave123"}
    )
    assert login.status_code == 200
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert cliente.get("/clientes/me", headers=headers).status_code == 409


def _token(sub, rol, *, secret=None, algorithm=None, exp=None):
    return jwt.encode(
        {
            "sub": sub,
            "rol": rol,
            "exp": exp or datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        secret or seguridad.CLAVE_SECRETA,
        algorithm=algorithm or seguridad.ALGORITMO,
    )


def test_token_expirado_se_rechaza(cliente):
    token = _token(
        "tester", "admin", exp=datetime.now(timezone.utc) - timedelta(minutes=1)
    )
    assert cliente.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_token_con_firma_incorrecta_se_rechaza(cliente):
    token = _token("tester", "admin", secret="clave equivocada suficientemente larga")
    assert cliente.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_token_con_algoritmo_no_permitido_se_rechaza(cliente):
    token = _token("tester", "admin", algorithm="HS512", secret="x" * 64)
    assert cliente.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_usuario_desactivado_despues_del_login_pierde_acceso(cliente):
    login = cliente.post("/auth/login", data={"username": "tester", "password": "clave123"})
    token = login.json()["access_token"]
    conexion = database.obtener_conexion()
    try:
        conexion.execute("UPDATE usuarios SET activo=0 WHERE username='tester'")
        conexion.commit()
    finally:
        conexion.close()
    respuesta = cliente.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert respuesta.status_code == 401


def test_permisos_usan_rol_actual_de_base_de_datos_no_claim(cliente):
    token_admin_claim_cliente = _token("tester", "cliente")
    assert cliente.get(
        "/reportes/ventas",
        headers={"Authorization": f"Bearer {token_admin_claim_cliente}"},
    ).status_code == 200

    _, client_headers = autenticar_cliente(cliente)
    token_cliente_claim_admin = _token(
        "cliente_nuevo", "admin"
    )
    assert cliente.get(
        "/reportes/ventas",
        headers={"Authorization": f"Bearer {token_cliente_claim_admin}"},
    ).status_code == 403


def test_cliente_no_puede_ejecutar_operaciones_de_escritura_internas(cliente):
    _, headers = autenticar_cliente(cliente)
    cuerpo_producto = {
        "nombre": "Producto intruso", "tipo": "pastel", "precio_base": 100
    }
    cuerpo_ingrediente = {"nombre": "Intruso", "unidad": "kg", "existencia": 1}
    cuerpo_receta = {"producto_id": 1, "ingrediente_id": 1, "cantidad": 1}
    cuerpo_pedido = {
        "cliente_id": 1,
        "fecha_entrega": "2027-01-01",
        "direccion": "Direccion",
        "anticipo": 500,
        "detalles": [{"producto_id": 1, "cantidad": 1}],
    }
    respuestas = [
        cliente.post("/productos/", json=cuerpo_producto, headers=headers),
        cliente.put("/productos/1", json=cuerpo_producto, headers=headers),
        cliente.post("/ingredientes/", json=cuerpo_ingrediente, headers=headers),
        cliente.put("/ingredientes/1", json=cuerpo_ingrediente, headers=headers),
        cliente.post("/receta/", json=cuerpo_receta, headers=headers),
        cliente.put("/receta/1", json=cuerpo_receta, headers=headers),
        cliente.post("/pedidos/", json=cuerpo_pedido, headers=headers),
        cliente.put("/pedidos/1", json={
            "fecha_entrega": "2027-01-01", "direccion": "Direccion", "anticipo": 500
        }, headers=headers),
        cliente.put("/pedidos/1/estado", json={"estado": "cancelado"}, headers=headers),
        cliente.delete("/pedidos/1", headers=headers),
    ]
    assert [r.status_code for r in respuestas] == [403] * len(respuestas)


def test_clave_secreta_falla_rapido_si_falta_o_es_corta(monkeypatch):
    monkeypatch.delenv("CLAVE_SECRETA", raising=False)
    with pytest.raises(RuntimeError, match="Falta CLAVE_SECRETA"):
        seguridad.cargar_clave_secreta()
    monkeypatch.setenv("CLAVE_SECRETA", "clave-corta")
    with pytest.raises(RuntimeError, match="32 bytes"):
        seguridad.cargar_clave_secreta()


def test_registro_rechaza_esquema_parcial_antes_de_insertar(tmp_path, monkeypatch):
    ruta = tmp_path / "esquema_parcial.db"
    monkeypatch.setattr(database, "RUTA_BD", ruta)
    conexion = sqlite3.connect(ruta)
    try:
        conexion.executescript("""
            CREATE TABLE clientes (id INTEGER PRIMARY KEY, nombre TEXT, telefono TEXT,
                correo TEXT, direccion TEXT);
            CREATE TABLE usuarios (id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
                rol TEXT NOT NULL CHECK (rol IN ('admin','empleado','cliente')),
                activo INTEGER NOT NULL DEFAULT 1, cliente_id INTEGER);
        """)
        conexion.commit()
    finally:
        conexion.close()
    with pytest.raises(EsquemaClienteNoMigrado, match="FK"):
        UsuarioRepositorio().crear_cliente_con_usuario(
            {"nombre": "N", "telefono": "1", "correo": "n@example.test", "direccion": "D"},
            "nuevo", "hash",
        )
    conexion = sqlite3.connect(ruta)
    try:
        assert conexion.execute("SELECT COUNT(*) FROM clientes").fetchone()[0] == 0
        assert conexion.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0
    finally:
        conexion.close()
