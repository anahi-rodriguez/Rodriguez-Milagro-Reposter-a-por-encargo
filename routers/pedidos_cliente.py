import sqlite3
from datetime import date

from fastapi import APIRouter, Depends, HTTPException

from esquemas import PedidoClienteEntrada, PedidoClienteSalida
from modelos.pedido import DIAS_MINIMOS_ENTREGA, Pedido
from repositorios.cliente_repositorio import ClienteRepositorio
from repositorios.pedido_repositorio import PedidoRepositorio
from repositorios.producto_repositorio import ProductoRepositorio
from seguridad import solo_cliente

router = APIRouter(prefix="/clientes/me/pedidos", tags=["Pedidos del cliente"])
repo_pedidos = PedidoRepositorio()
repo_clientes = ClienteRepositorio()
repo_productos = ProductoRepositorio()


def _cliente_id_autenticado(usuario):
    cliente_id = usuario.get("cliente_id")
    if not cliente_id or repo_clientes.obtener_por_id(cliente_id) is None:
        raise HTTPException(
            status_code=409,
            detail="La cuenta no tiene una ficha de cliente disponible.",
        )
    return cliente_id


def _pedido_con_detalles(pedido):
    return {**pedido, "detalles": repo_pedidos.obtener_detalles(pedido["id"])}


@router.post("/", response_model=PedidoClienteSalida, status_code=201)
def crear_pedido_cliente(datos: PedidoClienteEntrada, usuario=Depends(solo_cliente)):
    cliente_id = _cliente_id_autenticado(usuario)
    lineas = []
    productos = []
    for detalle in datos.detalles:
        producto = repo_productos.obtener_catalogo_publico_por_id(detalle.producto_id)
        if producto is None:
            raise HTTPException(
                status_code=400,
                detail="Uno o más productos ya no están disponibles en el catálogo.",
            )
        productos.append(producto)
        lineas.append(
            {
                "producto_id": producto["id"],
                "cantidad": detalle.cantidad,
                "precio_unitario": producto["precio_base"],
                "personalizacion": detalle.personalizacion,
            }
        )

    total = Pedido.calcular_total(lineas)
    dias_preparacion = max(
        (producto.get("dias_preparacion") or DIAS_MINIMOS_ENTREGA for producto in productos),
        default=DIAS_MINIMOS_ENTREGA,
    )
    pedido = Pedido(date.today(), datos.fecha_entrega, datos.anticipo, total, dias_preparacion)
    if not pedido.validar_fecha_entrega():
        raise HTTPException(
            status_code=400,
            detail="La fecha de entrega no cumple el tiempo mínimo de preparación.",
        )
    if not pedido.validar_anticipo():
        raise HTTPException(
            status_code=400,
            detail="El anticipo debe cubrir al menos el 50 % del total calculado.",
        )

    datos_pedido = {
        "cliente_id": cliente_id,
        "fecha_pedido": date.today().isoformat(),
        "fecha_entrega": datos.fecha_entrega.isoformat(),
        "direccion": datos.direccion,
        "anticipo": datos.anticipo,
        "total": total,
        "estado": "pendiente",
    }
    try:
        nuevo_id = repo_pedidos.crear_con_detalles(datos_pedido, lineas)
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=400,
            detail="No se pudo guardar el pedido. Revisa los productos y vuelve a intentarlo.",
        )
    except sqlite3.Error:
        raise HTTPException(
            status_code=500,
            detail="No se pudo guardar el pedido. Intenta nuevamente más tarde.",
        )

    creado = repo_pedidos.obtener_por_cliente(nuevo_id, cliente_id)
    if creado is None:
        raise HTTPException(status_code=500, detail="No se pudo consultar el pedido creado.")
    return _pedido_con_detalles(creado)


@router.get("/", response_model=list[PedidoClienteSalida])
def listar_mis_pedidos(usuario=Depends(solo_cliente)):
    cliente_id = _cliente_id_autenticado(usuario)
    return [_pedido_con_detalles(pedido) for pedido in repo_pedidos.listar_por_cliente(cliente_id)]


@router.get("/{pedido_id}", response_model=PedidoClienteSalida)
def obtener_mi_pedido(pedido_id: int, usuario=Depends(solo_cliente)):
    cliente_id = _cliente_id_autenticado(usuario)
    pedido = repo_pedidos.obtener_por_cliente(pedido_id, cliente_id)
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado.")
    return _pedido_con_detalles(pedido)
