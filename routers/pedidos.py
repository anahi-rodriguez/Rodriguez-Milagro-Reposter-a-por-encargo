from datetime import date, timedelta

from fastapi import APIRouter, HTTPException

from esquemas import (
    IngredienteNecesarioSalida,
    PedidoActualizar,
    PedidoDetalleSalida,
    PedidoEntrada,
    PedidoSalida,
)
from modelos.pedido import DIAS_MINIMOS_ENTREGA, Pedido
from repositorios.cliente_repositorio import ClienteRepositorio
from repositorios.pedido_repositorio import PedidoRepositorio
from repositorios.producto_repositorio import ProductoRepositorio
from servicios.gestor_inventario import GestorInventario

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])
repo = PedidoRepositorio()
repo_clientes = ClienteRepositorio()
repo_productos = ProductoRepositorio()
gestor = GestorInventario(repo)


def pedido_completo(pedido_id):
    pedido = repo.obtener_por_id(pedido_id)
    pedido["detalles"] = repo.obtener_detalles(pedido_id)

    dias, _ = dias_de_preparacion(
        [detalle["producto_id"] for detalle in pedido["detalles"]]
    )

    fecha_entrega = date.fromisoformat(
        str(pedido["fecha_entrega"])[:10]
    )

    pedido["fecha_inicio_preparacion"] = (
        fecha_entrega - timedelta(days=dias)
    ).isoformat()

    return pedido


def dias_de_preparacion(producto_ids):
    """Devuelve los días de preparación que exige el pedido y el producto que los exige."""
    dias, limitante = 0, None
    for producto_id in producto_ids:
        producto = repo_productos.obtener_por_id(producto_id)
        dias_producto = producto.get("dias_preparacion", DIAS_MINIMOS_ENTREGA)
        if dias_producto > dias:
            dias, limitante = dias_producto, producto["nombre"]
    return (dias or DIAS_MINIMOS_ENTREGA), limitante

def agregar_fecha_inicio_preparacion(pedido):
    detalles = repo.obtener_detalles(pedido["id"])

    dias, _ = dias_de_preparacion(
        [detalle["producto_id"] for detalle in detalles]
    )

    fecha_entrega = date.fromisoformat(
        str(pedido["fecha_entrega"])[:10]
    )

    fecha_inicio = fecha_entrega - timedelta(days=dias)

    pedido["fecha_inicio_preparacion"] = fecha_inicio.isoformat()

    return pedido

def validar_reglas(pedido: Pedido, producto_limitante=None):
    if not pedido.validar_fecha_entrega():
        dias = "1 día" if pedido.dias_minimos == 1 else f"{pedido.dias_minimos} días"
        detalle = f"La fecha de entrega debe ser al menos {dias} después del pedido"
        detalle += f" (fecha mínima: {pedido.fecha_minima_entrega().isoformat()})"
        if producto_limitante:
            detalle += f". «{producto_limitante}» necesita ese tiempo de preparación"
        raise HTTPException(status_code=400, detail=detalle)
    if not pedido.validar_anticipo():
        raise HTTPException(
            status_code=400,
            detail=f"El anticipo debe ser al menos el 50 % del total (mínimo: L {pedido.anticipo_minimo():.2f})",
        )


@router.get("/", response_model=list[PedidoSalida])
def listar(estado: str | None = None):
    if estado:
        pedidos = repo.listar_por_estado(estado)
    else:
        pedidos = repo.obtener_todos()

    return [
        agregar_fecha_inicio_preparacion(pedido)
        for pedido in pedidos
    ]


@router.get("/{id}", response_model=PedidoDetalleSalida)
def obtener(id: int):
    if repo.obtener_por_id(id) is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return pedido_completo(id)


@router.post("/", response_model=PedidoDetalleSalida, status_code=201)
def crear(datos: PedidoEntrada):
    if repo_clientes.obtener_por_id(datos.cliente_id) is None:
        raise HTTPException(status_code=400, detail="El cliente no existe")

    lineas = []
    for d in datos.detalles:
        producto = repo_productos.obtener_por_id(d.producto_id)
        if producto is None:
            raise HTTPException(status_code=400, detail=f"El producto {d.producto_id} no existe")
        lineas.append({
            "producto_id": d.producto_id,
            "cantidad": d.cantidad,
            "precio_unitario": producto["precio_base"],
            "personalizacion": d.personalizacion,
        })

    hoy = date.today()
    total = Pedido.calcular_total(lineas)
    dias, limitante = dias_de_preparacion([l["producto_id"] for l in lineas])
    validar_reglas(Pedido(hoy, datos.fecha_entrega, datos.anticipo, total, dias), limitante)

    nuevo_id = repo.crear_con_detalles(
        {
            "cliente_id": datos.cliente_id,
            "fecha_pedido": hoy.isoformat(),
            "fecha_entrega": datos.fecha_entrega.isoformat(),
            "direccion": datos.direccion,
            "anticipo": datos.anticipo,
            "total": total,
            "estado": "pendiente",
        },
        lineas,
    )
    return pedido_completo(nuevo_id)


@router.put("/{id}", response_model=PedidoDetalleSalida)
def actualizar(id: int, datos: PedidoActualizar):
    existente = repo.obtener_por_id(id)
    if existente is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    if existente["estado"] in ("entregado", "cancelado"):
        raise HTTPException(
            status_code=400, detail="No se puede modificar un pedido entregado o cancelado"
        )

    dias, limitante = dias_de_preparacion([d["producto_id"] for d in repo.obtener_detalles(id)])
    validar_reglas(
        Pedido(
            date.fromisoformat(existente["fecha_pedido"]),
            datos.fecha_entrega, datos.anticipo, existente["total"], dias,
        ),
        limitante,
    )

    repo.actualizar(id, {
        **existente,
        "fecha_entrega": datos.fecha_entrega.isoformat(),
        "direccion": datos.direccion,
        "anticipo": datos.anticipo,
    })
    return pedido_completo(id)


@router.delete("/{id}")
def eliminar(id: int):
    if not repo.eliminar_con_detalles(id):
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return {"mensaje": "Pedido eliminado"}

@router.get("/{id}/ingredientes", response_model=list[IngredienteNecesarioSalida])
def ingredientes_del_pedido(id: int):
    if repo.obtener_por_id(id) is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return gestor.necesidades(id)


@router.put("/{id}/confirmar", response_model=PedidoDetalleSalida)
def confirmar(id: int):
    pedido = repo.obtener_por_id(id)
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    if pedido["estado"] != "pendiente":
        raise HTTPException(
            status_code=400, detail="Solo se puede confirmar un pedido pendiente"
        )

    faltantes = gestor.faltantes(id)
    if faltantes:
        detalle = ", ".join(
            f"{f['ingrediente']} (faltan {f['falta']} {f['unidad']})" for f in faltantes
        )
        raise HTTPException(
            status_code=400,
            detail=f"No se puede confirmar, faltan ingredientes: {detalle}",
        )

    gestor.descontar_por_pedido(id)
    return pedido_completo(id)