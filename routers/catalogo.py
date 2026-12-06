from fastapi import APIRouter, HTTPException

from esquemas import ProductoCatalogoSalida
from repositorios.producto_repositorio import ProductoRepositorio

router = APIRouter(prefix="/catalogo/productos", tags=["Catálogo público"])
repo = ProductoRepositorio()


@router.get("/", response_model=list[ProductoCatalogoSalida])
def listar_productos_publicos():
    """Lista el catálogo con una selección explícita de campos públicos."""
    return repo.listar_catalogo_publico()


@router.get("/{producto_id}", response_model=ProductoCatalogoSalida)
def detalle_producto_publico(producto_id: int):
    producto = repo.obtener_catalogo_publico_por_id(producto_id)
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto
