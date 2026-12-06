import re

from database import obtener_conexion
from repositorios.repositorio_base import RepositorioBase


class RegistroDuplicado(Exception):
    def __init__(self, campo):
        self.campo = campo
        super().__init__(campo)


class EsquemaClienteNoMigrado(Exception):
    pass


class UsuarioRepositorio(RepositorioBase):
    tabla = "usuarios"
    columnas = ["username", "password_hash", "rol", "activo"]

    def obtener_por_username(self, username):
        filas = self._consultar(
            "SELECT * FROM usuarios WHERE username = ?", (username,)
        )
        return filas[0] if filas else None

    def crear_cliente_con_usuario(self, cliente, username, password_hash):
        conexion = obtener_conexion()
        try:
            conexion.execute("BEGIN IMMEDIATE")
            self._validar_esquema_cliente(conexion)
            if conexion.execute(
                "SELECT 1 FROM usuarios WHERE username = ?", (username,)
            ).fetchone():
                raise RegistroDuplicado("username")
            correos = conexion.execute(
                "SELECT correo FROM clientes WHERE correo IS NOT NULL"
            )
            correo_normalizado = cliente["correo"].casefold()
            if any(fila["correo"].casefold() == correo_normalizado for fila in correos):
                raise RegistroDuplicado("correo")

            cursor = conexion.execute(
                """INSERT INTO clientes (nombre, telefono, correo, direccion)
                   VALUES (?, ?, ?, ?)""",
                (
                    cliente["nombre"],
                    cliente["telefono"],
                    cliente["correo"],
                    cliente["direccion"],
                ),
            )
            cliente_id = cursor.lastrowid
            cursor = conexion.execute(
                """INSERT INTO usuarios
                   (username, password_hash, rol, activo, cliente_id)
                   VALUES (?, ?, 'cliente', 1, ?)""",
                (username, password_hash, cliente_id),
            )
            usuario_id = cursor.lastrowid
            conexion.commit()
            return usuario_id, cliente_id
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    @staticmethod
    def _validar_esquema_cliente(conexion):
        """Comprueba la forma exacta requerida antes de crear datos de cliente."""
        tablas = {
            fila["name"]
            for fila in conexion.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        if not {"usuarios", "clientes"}.issubset(tablas):
            raise EsquemaClienteNoMigrado(
                "Esquema incompatible: faltan las tablas usuarios o clientes."
            )

        usuarios = list(conexion.execute("PRAGMA table_info(usuarios)"))
        nombres = [fila["name"] for fila in usuarios]
        esperadas = ["id", "username", "password_hash", "rol", "activo", "cliente_id"]
        if nombres != esperadas:
            raise EsquemaClienteNoMigrado(
                "Esquema incompatible en usuarios: columnas u orden inesperados."
            )
        por_nombre = {fila["name"]: fila for fila in usuarios}
        if (
            por_nombre["cliente_id"]["type"].upper() != "INTEGER"
            or por_nombre["cliente_id"]["notnull"] != 0
        ):
            raise EsquemaClienteNoMigrado(
                "Esquema incompatible: usuarios.cliente_id debe ser INTEGER nullable."
            )

        clientes = list(conexion.execute("PRAGMA table_info(clientes)"))
        cliente_pk = next((fila for fila in clientes if fila["name"] == "id"), None)
        if cliente_pk is None or cliente_pk["pk"] != 1:
            raise EsquemaClienteNoMigrado(
                "Esquema incompatible: clientes.id debe ser clave primaria."
            )

        fks = list(conexion.execute("PRAGMA foreign_key_list(usuarios)"))
        if len(fks) != 1 or (
            fks[0]["table"], fks[0]["from"], fks[0]["to"]
        ) != ("clientes", "cliente_id", "id"):
            raise EsquemaClienteNoMigrado(
                "Esquema incompatible: falta FK usuarios.cliente_id -> clientes.id."
            )

        indices = list(conexion.execute("PRAGMA index_list(usuarios)"))
        unique_ok = False
        username_unique = False
        for indice in indices:
            if not indice["unique"] or ("partial" in indice.keys() and indice["partial"]):
                continue
            columnas_indice = [
                fila["name"] for fila in conexion.execute(
                    f"PRAGMA index_info('{indice['name']}')"
                )
            ]
            if columnas_indice == ["cliente_id"]:
                unique_ok = True
            if columnas_indice == ["username"]:
                username_unique = True
        if not unique_ok or not username_unique:
            raise EsquemaClienteNoMigrado(
                "Esquema incompatible: faltan índices UNIQUE de cliente_id o username."
            )

        sql = conexion.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'"
        ).fetchone()["sql"]
        checks = re.findall(
            r"\bCHECK\s*\(\s*rol\s+IN\s*\(([^()]*)\)\s*\)",
            sql,
            flags=re.IGNORECASE,
        )
        role_checks = re.findall(r"\bCHECK\s*\(\s*rol\b", sql, re.IGNORECASE)
        all_checks = re.findall(r"\bCHECK\s*\(", sql, re.IGNORECASE)
        roles = []
        if len(checks) == 1:
            for valor in checks[0].split(","):
                coincidencia = re.fullmatch(r"\s*(['\"])([^'\"]+)\1\s*", valor)
                if coincidencia is None:
                    roles = []
                    break
                roles.append(coincidencia.group(2).casefold())
        if (
            len(checks) != 1
            or len(role_checks) != 1
            or len(all_checks) != 1
            or len(roles) != 3
            or set(roles) != {"admin", "empleado", "cliente"}
        ):
            raise EsquemaClienteNoMigrado(
                "Esquema incompatible: CHECK de rol debe permitir admin, empleado y cliente."
            )
