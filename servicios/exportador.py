import csv
import io


def generar_csv(filas, columnas):
    salida = io.StringIO(newline="")
    escritor = csv.DictWriter(
        salida,
        fieldnames=columnas,
        delimiter=";",
        lineterminator="\r\n"
    )
    escritor.writeheader()
    escritor.writerows(filas)
    return salida.getvalue()