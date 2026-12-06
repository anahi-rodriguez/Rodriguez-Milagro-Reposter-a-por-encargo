import sqlite3

import pytest

import database
from servicios import respaldo


@pytest.fixture
def base_temporal(tmp_path, monkeypatch):
    origen = tmp_path / "origen.db"
    conexion = sqlite3.connect(origen)
    try:
        conexion.execute("CREATE TABLE muestra (id INTEGER PRIMARY KEY, valor TEXT NOT NULL)")
        conexion.execute("INSERT INTO muestra (id, valor) VALUES (1, 'dato de ensayo')")
        conexion.commit()
    finally:
        conexion.close()

    carpeta = tmp_path / "respaldos"
    monkeypatch.setattr(database, "RUTA_BD", origen)
    monkeypatch.setattr(respaldo, "CARPETA", carpeta)
    return origen, carpeta


def _leer_valor(path):
    conexion = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return conexion.execute("SELECT valor FROM muestra WHERE id=1").fetchone()[0]
    finally:
        conexion.close()


def test_crea_respaldo_valido_y_abre_origen_en_solo_lectura(base_temporal, monkeypatch):
    origen, carpeta = base_temporal
    conexiones = []
    argumentos = []
    conectar_real = sqlite3.connect

    def conectar_observado(*args, **kwargs):
        argumentos.append((args, kwargs.copy()))
        conexion = conectar_real(*args, **kwargs)
        conexiones.append(conexion)
        return conexion

    monkeypatch.setattr(respaldo.sqlite3, "connect", conectar_observado)
    nombre = respaldo.crear_respaldo()
    destino = carpeta / nombre

    assert destino.is_file()
    assert _leer_valor(destino) == "dato de ensayo"
    assert any("?mode=ro" in str(args[0]) and kwargs.get("uri") is True for args, kwargs in argumentos)
    assert len(conexiones) == 4  # incluye la conexión usada por esta prueba para leer el resultado
    for conexion in conexiones:
        with pytest.raises(sqlite3.ProgrammingError):
            conexion.execute("SELECT 1")
    assert origen.exists()


def test_no_sobrescribe_si_el_nombre_generado_ya_existe(base_temporal, monkeypatch):
    _, carpeta = base_temporal
    carpeta.mkdir()
    nombre_existente = "reposteria_colision.db"
    protegido = carpeta / nombre_existente
    protegido.write_bytes(b"respaldo anterior que debe conservarse")
    contenido_anterior = protegido.read_bytes()
    candidatos = iter([nombre_existente, "reposteria_nombre_alternativo.db"])
    monkeypatch.setattr(respaldo, "_nombre_respaldo", lambda: next(candidatos))

    creado = respaldo.crear_respaldo()

    assert creado == "reposteria_nombre_alternativo.db"
    assert protegido.read_bytes() == contenido_anterior
    assert (carpeta / creado).is_file()


def test_nombres_son_unicos_en_creaciones_consecutivas(base_temporal):
    _, carpeta = base_temporal

    primero = respaldo.crear_respaldo()
    segundo = respaldo.crear_respaldo()

    assert primero != segundo
    assert (carpeta / primero).is_file()
    assert (carpeta / segundo).is_file()


def test_conserva_respaldos_anteriores_y_no_hace_limpieza_automatica(base_temporal):
    _, carpeta = base_temporal
    carpeta.mkdir()
    anteriores = {}
    for numero in range(8):
        path = carpeta / f"reposteria_anterior_{numero}.db"
        path.write_bytes(f"contenido anterior {numero}".encode())
        anteriores[path] = path.read_bytes()

    respaldo.crear_respaldo()

    assert all(path.exists() and path.read_bytes() == data for path, data in anteriores.items())
    assert len(list(carpeta.glob("reposteria_*.db"))) == 9


def test_fallo_de_copia_cierra_conexiones_y_no_publica_archivo_incompleto(
    base_temporal, monkeypatch
):
    _, carpeta = base_temporal
    conexiones = []
    conectar_real = sqlite3.connect

    def conectar_observado(*args, **kwargs):
        conexion = conectar_real(*args, **kwargs)
        conexiones.append(conexion)
        return conexion

    def fallar_copia(origen, copia):
        raise sqlite3.OperationalError("fallo de ensayo durante backup")

    monkeypatch.setattr(respaldo.sqlite3, "connect", conectar_observado)
    monkeypatch.setattr(respaldo, "_copiar_base", fallar_copia)

    with pytest.raises(sqlite3.OperationalError, match="fallo de ensayo"):
        respaldo.crear_respaldo()

    assert len(conexiones) == 2
    for conexion in conexiones:
        with pytest.raises(sqlite3.ProgrammingError):
            conexion.execute("SELECT 1")
    assert list(carpeta.glob("reposteria_*.db")) == []
    assert list(carpeta.glob("*.partial")) == []
