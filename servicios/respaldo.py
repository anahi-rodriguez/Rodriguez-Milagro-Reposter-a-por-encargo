import os
import sqlite3
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import database

CARPETA = Path(__file__).parent.parent / "respaldos"


def _nombre_respaldo():
    return f"reposteria_{datetime.now():%Y%m%d_%H%M%S_%f}_{uuid4().hex}.db"


def _copiar_base(origen, copia):
    origen.backup(copia)


def _validar_respaldo(ruta):
    conexion = sqlite3.connect(ruta.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        integridad = [fila[0] for fila in conexion.execute("PRAGMA integrity_check")]
        claves_foraneas = list(conexion.execute("PRAGMA foreign_key_check"))
        if integridad != ["ok"] or claves_foraneas:
            raise sqlite3.DatabaseError("El respaldo no pasó las comprobaciones de integridad")
    finally:
        conexion.close()


def _publicar_sin_sobrescribir(temporal):
    for _ in range(100):
        nombre = _nombre_respaldo()
        destino = CARPETA / nombre
        try:
            # Enlace atómico que falla si el nombre ya existe; nunca reemplaza.
            os.link(temporal, destino)
            return nombre
        except FileExistsError:
            continue
    raise FileExistsError("No se pudo reservar un nombre único para el respaldo")


def crear_respaldo():
    CARPETA.mkdir(parents=True, exist_ok=True)
    descriptor, nombre_temporal = tempfile.mkstemp(
        prefix=".reposteria_", suffix=".partial", dir=CARPETA
    )
    os.close(descriptor)
    temporal = Path(nombre_temporal)
    origen = None
    copia = None
    try:
        ruta_origen = Path(database.RUTA_BD).resolve(strict=True)
        uri_origen = ruta_origen.as_uri() + "?mode=ro"
        origen = sqlite3.connect(uri_origen, uri=True)
        copia = sqlite3.connect(temporal)
        _copiar_base(origen, copia)
        copia.close()
        copia = None
        origen.close()
        origen = None

        _validar_respaldo(temporal)
        return _publicar_sin_sobrescribir(temporal)
    finally:
        try:
            if copia is not None:
                copia.close()
        finally:
            try:
                if origen is not None:
                    origen.close()
            finally:
                # Solo se quita el archivo temporal privado; nunca se borran respaldos.
                temporal.unlink(missing_ok=True)


def listar_respaldos():
    if not CARPETA.exists():
        return []
    return sorted((p.name for p in CARPETA.glob("reposteria_*.db")), reverse=True)


class HiloRespaldo(threading.Thread):
    def __init__(self, intervalo_segundos=300):
        super().__init__(daemon=True)
        self.intervalo = intervalo_segundos
        self._detener = threading.Event()

    def run(self):
        while True:
            try:
                crear_respaldo()
            except Exception as error:
                print(f"[respaldo] error: {error}")
            if self._detener.wait(self.intervalo):
                break

    def detener(self):
        self._detener.set()
