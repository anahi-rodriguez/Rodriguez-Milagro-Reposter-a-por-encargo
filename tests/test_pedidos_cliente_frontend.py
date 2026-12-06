from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "static" / "tienda.html").read_text(encoding="utf-8-sig")
TIENDA = (RAIZ / "static" / "tienda.js").read_text(encoding="utf-8-sig")
AUTH = (RAIZ / "static" / "tienda-auth.js").read_text(encoding="utf-8-sig")


def test_tienda_tiene_confirmacion_y_historial_de_pedidos():
    for selector in (
        'id="dialogo-confirmar-pedido"',
        'id="form-confirmar-pedido"',
        'id="fecha-entrega-pedido"',
        'id="dialogo-mis-pedidos"',
        'id="lista-mis-pedidos"',
        'id="abrir-mis-pedidos"',
    ):
        assert selector in HTML


def test_frontend_solo_envia_identificadores_cantidades_y_datos_de_pedido():
    assert 'fetch("/clientes/me/pedidos/"' in AUTH
    assert 'method: "POST"' in AUTH
    assert "producto_id: product_id" in AUTH
    assert "cantidad: quantity" in AUTH
    assert "precio_unitario" not in AUTH[AUTH.index("async function confirmarPedido"):AUTH.index("function agregarPedidoAlHistorial")]
    assert "cliente_id" not in AUTH[AUTH.index("async function confirmarPedido"):AUTH.index("function agregarPedidoAlHistorial")]


def test_carrito_se_vacia_solo_despues_de_respuesta_exitosa():
    funcion = AUTH[AUTH.index("async function confirmarPedido"):AUTH.index("function agregarPedidoAlHistorial")]
    assert funcion.index("if (!respuesta.ok) throw") < funcion.index("vaciarCarritoTrasPedidoCreado")
    assert "carritoLimpiado ?" in funcion
    assert "El navegador no pudo borrar la copia guardada del carrito." in funcion
    assert "obtenerResumenCarrito()" in TIENDA
    assert "vaciarCarritoTrasPedidoCreado" in TIENDA


def test_historial_usa_dom_textual_y_endpoint_del_usuario_actual():
    assert 'fetch("/clientes/me/pedidos/"' in AUTH
    assert "textContent = `Mi pedido ${indice + 1}" in AUTH
    assert 'document.querySelector("#lista-mis-pedidos").append(articulo)' in AUTH
    assert 'fetch("/pedidos/${' not in AUTH
