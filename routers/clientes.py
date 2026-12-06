import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from esquemas import ClienteEntrada, ClienteSalida
from repositorios.cliente_repositorio import ClienteRepositorio
from seguridad import admin_para_borrar, solo_cliente

router = APIRouter(prefix="/clientes", tags=["Clientes"])
repo = ClienteRepositorio()


def _cliente_del_usuario(usuario):
    cliente_id = usuario["cliente_id"]
    if cliente_id is None:
        raise HTTPException(
            status_code=409, detail="La cuenta no tiene una ficha de cliente vinculada"
        )
    cliente = repo.obtener_por_id(cliente_id)
    if cliente is None:
        raise HTTPException(
            status_code=409, detail="La ficha vinculada a la cuenta no existe"
        )
    return cliente


@router.get("/me", response_model=ClienteSalida)
def mi_ficha(usuario=Depends(solo_cliente)):
    return _cliente_del_usuario(usuario)


@router.put("/me", response_model=ClienteSalida)
def actualizar_mi_ficha(
    datos: ClienteEntrada, usuario=Depends(solo_cliente)
):
    cliente = _cliente_del_usuario(usuario)
    try:
        actualizado = repo.actualizar(cliente["id"], datos.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="El correo ya esta registrado")
    if not actualizado:
        raise HTTPException(status_code=404, detail="Ficha no encontrada")
    return repo.obtener_por_id(cliente["id"])


@router.get("/", response_model=list[ClienteSalida],
            dependencies=[Depends(admin_para_borrar)])
def listar(buscar: str | None = None):
    if buscar:
        return repo.buscar_por_nombre(buscar)
    return repo.obtener_todos()


@router.get("/{id}", response_model=ClienteSalida,
            dependencies=[Depends(admin_para_borrar)])
def obtener(id: int):
    cliente = repo.obtener_por_id(id)
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente


@router.post("/", response_model=ClienteSalida, status_code=201,
             dependencies=[Depends(admin_para_borrar)])
def crear(cliente: ClienteEntrada):
    try:
        nuevo_id = repo.crear(cliente.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Ya existe un cliente con ese correo")
    return repo.obtener_por_id(nuevo_id)


@router.put("/{id}", response_model=ClienteSalida,
            dependencies=[Depends(admin_para_borrar)])
def actualizar(id: int, cliente: ClienteEntrada):
    try:
        actualizado = repo.actualizar(id, cliente.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Ya existe un cliente con ese correo")
    if not actualizado:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return repo.obtener_por_id(id)


@router.delete("/{id}", dependencies=[Depends(admin_para_borrar)])
def eliminar(id: int):
    try:
        eliminado = repo.eliminar(id)
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=400, detail="No se puede eliminar: el cliente tiene pedidos"
        )
    if not eliminado:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return {"mensaje": "Cliente eliminado"}
