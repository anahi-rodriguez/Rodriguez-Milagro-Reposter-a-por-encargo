from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "static" / "tienda.html").read_text(encoding="utf-8-sig")
AUTH = (RAIZ / "static" / "tienda-auth.js").read_text(encoding="utf-8-sig")
TIENDA = (RAIZ / "static" / "tienda.js").read_text(encoding="utf-8-sig")
PANEL = (RAIZ / "static" / "app.js").read_text(encoding="utf-8-sig")


def test_formularios_solicitan_datos_del_backend_sin_selector_de_rol():
    for campo in (
        'name="nombre"',
        'name="telefono"',
        'name="correo"',
        'name="direccion"',
        'name="username"',
        'name="password"',
        'name="confirmar_password"',
    ):
        assert campo in HTML
    assert 'name="rol"' not in HTML
    assert 'name="cliente_id"' not in HTML


def test_sesion_cliente_usa_session_storage_y_consulta_usuario_real():
    assert 'sessionStorage.setItem(SESION_CLIENTE, token)' in AUTH
    assert 'sessionStorage.getItem(SESION_CLIENTE)' in AUTH
    assert "localStorage.setItem(SESION_CLIENTE" not in AUTH
    assert 'fetch("/auth/me"' in AUTH
    assert 'usuario.rol === "cliente"' in AUTH
    assert 'usuario.cliente_id' in AUTH


def test_perfil_usa_rutas_propias_sin_id_enviado_por_frontend():
    assert 'fetch("/clientes/me"' in AUTH
    assert 'method: "PUT"' in AUTH
    assert 'cliente_id' not in AUTH[AUTH.index("async function guardarPerfil"):AUTH.index("function cerrarSesionCliente")]


def test_cierre_y_cambio_de_cuenta_conservan_carritos_separados():
    assert 'const CLAVE_CARRITO = "dulceEncargoCarritoV1"' in TIENDA
    assert 'const PREFIJO_CARRITO_USUARIO = "dulceEncargoCarritoUsuario_"' in TIENDA
    assert "transferirCarritoInvitadoAUsuario" in AUTH
    assert "cargarCarritoInvitado" in AUTH
    assert "function cerrarSesionCliente()" in AUTH
    assert 'sessionStorage.removeItem(SESION_CLIENTE)' in AUTH


def test_panel_confirma_el_rol_en_backend_antes_de_mostrarse():
    assert 'llamarApi("/auth/me")' in PANEL
    assert '["admin", "empleado"].includes(usuario.rol)' in PANEL
    assert "function mostrarApp(usuarioAutorizado)" in PANEL
