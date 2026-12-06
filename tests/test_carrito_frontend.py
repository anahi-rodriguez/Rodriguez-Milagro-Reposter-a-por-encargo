from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "static" / "tienda.html").read_text(encoding="utf-8-sig")
JS = (RAIZ / "static" / "tienda.js").read_text(encoding="utf-8-sig")


def test_interfaz_del_carrito_tiene_controles_necesarios():
    for selector in (
        'id="abrir-carrito"',
        'id="contador-carrito"',
        'id="dialogo-carrito"',
        'id="lineas-carrito"',
        'id="vaciar-carrito"',
        'id="continuar-compra"',
        'id="detalle-agregar"',
    ):
        assert selector in HTML


def test_carrito_declara_operaciones_de_cantidad_y_eliminacion():
    for funcion in (
        "function agregarAlCarrito(",
        "function incrementarCantidad(",
        "function disminuirCantidad(",
        "function eliminarProductoCarrito(",
        "function vaciarCarrito(",
        "function renderizarCarrito(",
    ):
        assert funcion in JS


def test_persistencia_usa_solo_identificador_y_cantidad():
    assert "localStorage.getItem(clave)" in JS
    assert "localStorage.setItem(clave" in JS
    assert "items.push({ product_id, quantity })" in JS
    assert "precio_base" not in JS[JS.index("function persistirCarrito"):JS.index("function eliminarDatosGuardados")]


def test_recuperacion_valida_datos_y_descarta_productos_ausentes():
    assert "Number.isSafeInteger(id)" in JS
    assert "Number.isSafeInteger(cantidad)" in JS
    assert "cantidad > MAX_CANTIDAD" in JS
    assert "catalogoPorId.has(id)" in JS
    assert "function conciliarCarritoConCatalogo()" in JS
    assert "localStorage.removeItem(clave)" in JS


def test_calculo_usa_precio_actual_del_catalogo_y_no_persistido():
    assert "const importe = precio * cantidad;" in JS
    assert "const precio = Number(producto.precio_base);" in JS
    assert 'fetch("/catalogo/productos")' in JS
    assert "La confirmación y creación de pedidos se habilitará en una etapa posterior." in JS
