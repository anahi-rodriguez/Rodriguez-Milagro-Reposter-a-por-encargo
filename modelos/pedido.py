from datetime import date, timedelta

PORCENTAJE_ANTICIPO = 0.5
DIAS_MINIMOS_ENTREGA = 2  # se usa solo si no se conoce el tiempo de preparación de los productos


class Pedido:
    def __init__(self, fecha_pedido: date, fecha_entrega: date, anticipo: float, total: float,
                 dias_minimos: int = DIAS_MINIMOS_ENTREGA):
        self.fecha_pedido = fecha_pedido
        self.fecha_entrega = fecha_entrega
        self.anticipo = anticipo
        self.total = total
        self.dias_minimos = dias_minimos  # lo define el producto que más tarda en prepararse

    @staticmethod
    def calcular_total(lineas):
        return round(sum(l["precio_unitario"] * l["cantidad"] for l in lineas), 2)

    def anticipo_minimo(self):
        return round(self.total * PORCENTAJE_ANTICIPO, 2)

    def validar_anticipo(self):
        return self.anticipo >= self.anticipo_minimo()

    def fecha_minima_entrega(self):
        return self.fecha_pedido + timedelta(days=self.dias_minimos)

    def validar_fecha_entrega(self):
        return self.fecha_entrega >= self.fecha_minima_entrega()    