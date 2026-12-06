from repositorios.repositorio_base import RepositorioBase


class ProductoRepositorio(RepositorioBase):
    tabla = "productos"
    columnas = ["nombre", "tipo", "precio_base", "dias_preparacion"]

    def buscar_por_nombre(self, texto):
        return self._consultar(
            "SELECT * FROM productos WHERE nombre LIKE ?", (f"%{texto}%",)
        )

    def listar_por_tipo(self, tipo):
        return self._consultar("SELECT * FROM productos WHERE tipo = ?", (tipo,))

    def listar_catalogo_publico(self):
        return self._consultar(
            """
            SELECT id, nombre, tipo, precio_base, dias_preparacion
            FROM productos
            ORDER BY nombre COLLATE NOCASE, id
            """
        )

    def obtener_catalogo_publico_por_id(self, id):
        filas = self._consultar(
            """
            SELECT id, nombre, tipo, precio_base, dias_preparacion
            FROM productos
            WHERE id = ?
            """,
            (id,),
        )
        return filas[0] if filas else None