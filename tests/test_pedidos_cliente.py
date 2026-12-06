from datetime import date, timedelta

import database
from repositorios.usuario_repositorio import UsuarioRepositorio
from seguridad import encriptar_password


def _registro(username):
    return {
        "nombre": "Cliente de Prueba",
        "telefono": "9999-0001",
        "correo": f"{username}@example.test",
        "direccion": "Dirección ficticia de pruebas",
        "username": username,
        "password": "ClavePrueba2026!",
        "confirmar_password": "ClavePrueba2026!",
    }


def _sesion_cliente(cliente, username="cliente_pedidos"):
    registro = cliente.post("/auth/registro", json=_registro(username))
    assert registro.status_code == 201
    login = cliente.post(
        "/auth/login",
        data={"username": username, "password": "ClavePrueba2026!"},
    )
    assert login.status_code == 200
    return {"Authorization": "Bearer " + login.json()["access_token"]}


def _pedido(**cambios):
    datos = {
        "fecha_entrega": (date.today() + timedelta(days=10)).isoformat(),
        "direccion": "Dirección de entrega ficticia",
        "anticipo": 225,
        "detalles": [{"producto_id": 1, "cantidad": 1}],
    }
    datos.update(cambios)
    return datos


def _conteos():
    conexion = database.obtener_conexion()
    try:
        pedidos = conexion.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
        detalles = conexion.execute("SELECT COUNT(*) FROM detalle_pedido").fetchone()[0]
        return pedidos, detalles
    finally:
        conexion.close()


def test_cliente_autenticado_crea_pedido_con_total_calculado_por_servidor(cliente):
    headers = _sesion_cliente(cliente)
    respuesta = cliente.post("/clientes/me/pedidos/", json=_pedido(), headers=headers)
    assert respuesta.status_code == 201
    pedido = respuesta.json()
    assert pedido["total"] == 450
    assert pedido["estado"] == "pendiente"
    assert pedido["detalles"][0]["precio_unitario"] == 450
    assert "cliente_id" not in pedido


def test_crear_pedido_requiere_sesion_de_cliente(cliente):
    assert cliente.post("/clientes/me/pedidos/", json=_pedido()).status_code == 401
    assert cliente.get("/clientes/me/pedidos/").status_code == 401


def test_admin_y_empleado_no_pueden_usar_ruta_exclusiva_de_cliente(api, cliente):
    assert api.post("/clientes/me/pedidos/", json=_pedido()).status_code == 403
    UsuarioRepositorio().crear({
        "username": "empleado_pedidos",
        "password_hash": encriptar_password("ClavePrueba2026!"),
        "rol": "empleado",
        "activo": 1,
    })
    login = cliente.post(
        "/auth/login",
        data={"username": "empleado_pedidos", "password": "ClavePrueba2026!"},
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert cliente.post("/clientes/me/pedidos/", json=_pedido(), headers=headers).status_code == 403


def test_cliente_no_puede_enviar_cliente_id_estado_ni_campos_de_precio(cliente):
    headers = _sesion_cliente(cliente)
    before = _conteos()
    for campo, valor in (
        ("cliente_id", 2),
        ("estado", "confirmado"),
        ("total", 0.01),
        ("precio_unitario", 0.01),
    ):
        respuesta = cliente.post(
            "/clientes/me/pedidos/", json=_pedido(**{campo: valor}), headers=headers
        )
        assert respuesta.status_code == 422
    assert _conteos() == before


def test_datos_de_otro_cliente_no_se_aceptan_y_el_total_se_toma_del_catalogo(cliente):
    headers = _sesion_cliente(cliente)
    datos = _pedido(anticipo=450, detalles=[{"producto_id": 1, "cantidad": 2}])
    respuesta = cliente.post("/clientes/me/pedidos/", json=datos, headers=headers)
    assert respuesta.status_code == 201
    assert respuesta.json()["total"] == 900
    assert respuesta.json()["detalles"][0]["precio_unitario"] == 450


def test_cantidades_invalidas_y_producto_inexistente_se_rechazan(cliente):
    headers = _sesion_cliente(cliente)
    for cantidad in (0, -1):
        respuesta = cliente.post(
            "/clientes/me/pedidos/",
            json=_pedido(detalles=[{"producto_id": 1, "cantidad": cantidad}]),
            headers=headers,
        )
        assert respuesta.status_code == 422
    antes = _conteos()
    respuesta = cliente.post(
        "/clientes/me/pedidos/",
        json=_pedido(detalles=[{"producto_id": 9999, "cantidad": 1}]),
        headers=headers,
    )
    assert respuesta.status_code == 400
    assert _conteos() == antes


def test_error_al_insertar_detalle_revierte_el_pedido_completo(cliente):
    headers = _sesion_cliente(cliente)
    antes = _conteos()
    conexion = database.obtener_conexion()
    try:
        conexion.execute("""CREATE TRIGGER falla_detalle BEFORE INSERT ON detalle_pedido
            BEGIN SELECT RAISE(ABORT, 'fallo interno de prueba'); END""")
        conexion.commit()
    finally:
        conexion.close()
    respuesta = cliente.post("/clientes/me/pedidos/", json=_pedido(), headers=headers)
    assert respuesta.status_code == 400
    assert "fallo interno de prueba" not in respuesta.text
    assert _conteos() == antes


def test_pedido_pendiente_no_descuenta_inventario_y_personal_conserva_confirmacion(api, cliente):
    headers = _sesion_cliente(cliente)
    conexion = database.obtener_conexion()
    try:
        antes = conexion.execute("SELECT id, existencia FROM ingredientes ORDER BY id").fetchall()
        antes = [(fila["id"], fila["existencia"]) for fila in antes]
    finally:
        conexion.close()
    creado = cliente.post("/clientes/me/pedidos/", json=_pedido(), headers=headers)
    assert creado.status_code == 201
    assert creado.json()["estado"] == "pendiente"
    conexion = database.obtener_conexion()
    try:
        despues = conexion.execute("SELECT id, existencia FROM ingredientes ORDER BY id").fetchall()
        despues = [(fila["id"], fila["existencia"]) for fila in despues]
    finally:
        conexion.close()
    assert despues == antes
    confirmado = api.put(f"/pedidos/{creado.json()['id']}/confirmar")
    assert confirmado.status_code == 200
    assert confirmado.json()["estado"] == "confirmado"


def test_historial_y_detalle_solo_muestran_pedidos_propios(cliente):
    headers_a = _sesion_cliente(cliente, "cliente_historial_a")
    headers_b = _sesion_cliente(cliente, "cliente_historial_b")
    pedido = cliente.post("/clientes/me/pedidos/", json=_pedido(), headers=headers_a).json()
    propios = cliente.get("/clientes/me/pedidos/", headers=headers_a)
    ajenos = cliente.get("/clientes/me/pedidos/", headers=headers_b)
    assert propios.status_code == 200
    assert [item["id"] for item in propios.json()] == [pedido["id"]]
    assert ajenos.status_code == 200
    assert all(item["id"] != pedido["id"] for item in ajenos.json())
    assert cliente.get(f"/clientes/me/pedidos/{pedido['id']}", headers=headers_b).status_code == 404


def test_cliente_no_puede_modificar_estado_y_personal_conserva_creacion(api, cliente):
    headers = _sesion_cliente(cliente)
    propio = cliente.post("/clientes/me/pedidos/", json=_pedido(), headers=headers)
    assert propio.status_code == 201
    assert cliente.put(
        f"/clientes/me/pedidos/{propio.json()['id']}", json={"estado": "entregado"}, headers=headers
    ).status_code == 405
    assert cliente.put(
        f"/pedidos/{propio.json()['id']}/estado", json={"estado": "cancelado"}, headers=headers
    ).status_code == 403
    staff = api.post("/pedidos/", json={
        "cliente_id": 1,
        "fecha_entrega": (date.today() + timedelta(days=10)).isoformat(),
        "direccion": "Dirección del pedido interno",
        "anticipo": 225,
        "detalles": [{"producto_id": 1, "cantidad": 1}],
    })
    assert staff.status_code == 201
