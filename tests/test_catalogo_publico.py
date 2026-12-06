from repositorios.usuario_repositorio import UsuarioRepositorio
from seguridad import encriptar_password


def test_catalogo_publico_sin_autenticacion_muestra_solo_campos_publicos(cliente):
    respuesta = cliente.get("/catalogo/productos")

    assert respuesta.status_code == 200
    productos = respuesta.json()
    assert len(productos) == 10
    assert {producto["nombre"] for producto in productos}
    assert all(
        set(producto) == {"id", "nombre", "tipo", "precio_base", "dias_preparacion"}
        for producto in productos
    )
    assert all(producto["precio_base"] > 0 for producto in productos)


def test_detalle_publico_encuentra_producto(cliente):
    respuesta = cliente.get("/catalogo/productos/1")

    assert respuesta.status_code == 200
    producto = respuesta.json()
    assert producto["id"] == 1
    assert producto["nombre"] == "Pastel de chocolate"


def test_detalle_publico_devuelve_404_para_producto_inexistente(cliente):
    respuesta = cliente.get("/catalogo/productos/999")

    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "Producto no encontrado"


def test_catalogo_y_detalle_son_solo_lectura(cliente):
    assert cliente.post("/catalogo/productos", json={}).status_code == 405
    assert cliente.put("/catalogo/productos/1", json={}).status_code == 405
    assert cliente.delete("/catalogo/productos/1").status_code == 405


def test_rutas_administrativas_de_productos_siguen_protegidas(cliente):
    nuevo = {
        "nombre": "Producto no creado",
        "tipo": "pastel",
        "precio_base": 10,
        "dias_preparacion": 2,
    }

    assert cliente.get("/productos/").status_code == 401
    assert cliente.post("/productos/", json=nuevo).status_code == 401
    assert cliente.put("/productos/1", json=nuevo).status_code == 401
    assert cliente.delete("/productos/1").status_code == 401


def test_admin_conserva_creacion_edicion_y_eliminacion_de_productos(api):
    nuevo = {
        "nombre": "Producto temporal de prueba",
        "tipo": "pastel",
        "precio_base": 25,
        "dias_preparacion": 2,
    }
    creado = api.post("/productos/", json=nuevo)
    assert creado.status_code == 201
    producto_id = creado.json()["id"]

    editado = api.put(
        "/productos/" + str(producto_id),
        json={**nuevo, "nombre": "Producto temporal editado"},
    )
    assert editado.status_code == 200
    assert editado.json()["nombre"] == "Producto temporal editado"

    eliminado = api.delete("/productos/" + str(producto_id))
    assert eliminado.status_code == 200


def test_empleado_conserva_lectura_y_no_puede_modificar_productos(api):
    UsuarioRepositorio().crear({
        "username": "empleado_catalogo_test",
        "password_hash": encriptar_password("clave-temporal-pruebas"),
        "rol": "empleado",
        "activo": 1,
    })
    acceso = api.post(
        "/auth/login",
        data={"username": "empleado_catalogo_test", "password": "clave-temporal-pruebas"},
    )
    assert acceso.status_code == 200
    headers = {"Authorization": "Bearer " + acceso.json()["access_token"]}
    nuevo = {
        "nombre": "Producto que empleado no puede crear",
        "tipo": "pastel",
        "precio_base": 25,
        "dias_preparacion": 2,
    }

    assert api.get("/productos/", headers=headers).status_code == 200
    assert api.post("/productos/", json=nuevo, headers=headers).status_code == 403
    assert api.put("/productos/1", json=nuevo, headers=headers).status_code == 403
    assert api.delete("/productos/1", headers=headers).status_code == 403


def test_pagina_publica_y_recursos_estaticos_cargan(cliente):
    pagina = cliente.get("/tienda")
    css = cliente.get("/app/tienda.css")
    javascript = cliente.get("/app/tienda.js")

    assert pagina.status_code == 200
    assert "Dulce Encargo" in pagina.text
    assert css.status_code == 200
    assert "grid-template-columns" in css.text
    assert javascript.status_code == 200
    assert "cargarCatalogo" in javascript.text
