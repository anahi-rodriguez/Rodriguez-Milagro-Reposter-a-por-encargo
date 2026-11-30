from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from esquemas import PedidoDetalleSalida
from routers.pedidos import gestor, pedido_completo, repo

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])

# Hacia qué estados se puede pasar desde cada estado.
# (pendiente -> confirmado se hace con PUT /pedidos/{id}/confirmar, porque descuenta ingredientes)
TRANSICIONES = {
    "pendiente": {"cancelado"},
    "confirmado": {"en_preparacion", "entregado", "cancelado"},
    "en_preparacion": {"entregado", "cancelado"},
}


class CambioEstado(BaseModel):
    estado: Literal["en_preparacion", "entregado", "cancelado"]


@router.put("/{id}/estado", response_model=PedidoDetalleSalida)
def cambiar_estado(id: int, datos: CambioEstado):
    pedido = repo.obtener_por_id(id)
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    permitidos = TRANSICIONES.get(pedido["estado"], set())
    if datos.estado not in permitidos:
        raise HTTPException(
            status_code=400,
            detail=f"No se puede pasar un pedido de «{pedido['estado']}» a «{datos.estado}»",
        )

    # Si el pedido ya había descontado ingredientes (estaba confirmado), al cancelar se devuelven
    devolver = datos.estado == "cancelado" and pedido["estado"] in ("confirmado", "en_preparacion")
    gestor.cambiar_estado(id, datos.estado, devolver)
    return pedido_completo(id)