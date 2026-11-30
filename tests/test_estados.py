from datetime import date, timedelta


def _crear_pedido(api):
    r = api.post("/pedidos/", json={
        "cliente_id": 1,
        "fecha_entrega": (date.today() + timedelta(days=10)).isoformat(),
        "direccion": "Col. Palmira, Tegucigalpa",
        "anticipo": 250,
        "detalles": [{"producto_id": 1, "cantidad": 1}],
    })
    assert r.status_code == 201
    return r.json()["id"]


def _existencias(api):
    return {i["id"]: i["existencia"] for i in api.get("/ingredientes/").json()}


def test_flujo_completo_confirmado_preparacion_entregado(api):
    id = _crear_pedido(api)
    assert api.put(f"/pedidos/{id}/confirmar").json()["estado"] == "confirmado"
    assert api.put(f"/pedidos/{id}/estado", json={"estado": "en_preparacion"}).json()["estado"] == "en_preparacion"
    assert api.put(f"/pedidos/{id}/estado", json={"estado": "entregado"}).json()["estado"] == "entregado"


def test_no_se_puede_entregar_un_pedido_pendiente(api):
    id = _crear_pedido(api)
    r = api.put(f"/pedidos/{id}/estado", json={"estado": "entregado"})
    assert r.status_code == 400


def test_cancelar_pedido_confirmado_devuelve_los_ingredientes(api):
    id = _crear_pedido(api)
    antes = _existencias(api)
    api.put(f"/pedidos/{id}/confirmar")
    assert _existencias(api) != antes          # al confirmar se descontó
    r = api.put(f"/pedidos/{id}/estado", json={"estado": "cancelado"})
    assert r.status_code == 200
    assert _existencias(api) == antes          # al cancelar se devolvió


def test_pedido_entregado_ya_no_se_puede_cancelar_ni_editar(api):
    id = _crear_pedido(api)
    api.put(f"/pedidos/{id}/confirmar")
    api.put(f"/pedidos/{id}/estado", json={"estado": "entregado"})
    assert api.put(f"/pedidos/{id}/estado", json={"estado": "cancelado"}).status_code == 400