import sqlite3

from database import RUTA_BD

conexion = sqlite3.connect(RUTA_BD)
columnas = [fila[1] for fila in conexion.execute("PRAGMA table_info(productos)")]

if "dias_preparacion" in columnas:
    print("La columna ya existe. No se hizo ningún cambio.")
    raise SystemExit

conexion.execute(
    "ALTER TABLE productos ADD COLUMN dias_preparacion INTEGER NOT NULL DEFAULT 2 "
    "CHECK (dias_preparacion BETWEEN 1 AND 30)"
)
conexion.execute("UPDATE productos SET dias_preparacion = 1 WHERE tipo IN ('cupcake', 'galleta')")
conexion.execute("UPDATE productos SET dias_preparacion = 7 WHERE nombre LIKE 'Pastel de boda%'")
conexion.commit()
conexion.close()
print("Listo: cada producto ahora tiene sus días de preparación.")