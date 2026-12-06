from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from esquemas import (
    RegistroClienteEntrada,
    TokenSalida,
    UsuarioActualSalida,
)
from repositorios.cliente_repositorio import ClienteRepositorio
from repositorios.usuario_repositorio import (
    EsquemaClienteNoMigrado,
    RegistroDuplicado,
    UsuarioRepositorio,
)
from seguridad import (
    crear_token,
    encriptar_password,
    obtener_usuario_actual,
    verificar_password,
)

router = APIRouter(prefix="/auth", tags=["Autenticacion"])
repo = UsuarioRepositorio()
repo_clientes = ClienteRepositorio()


def _salida_usuario(usuario):
    cliente = None
    cliente_id = usuario.get("cliente_id")
    if cliente_id is not None:
        cliente = repo_clientes.obtener_por_id(cliente_id)
    return {
        "id": usuario["id"],
        "username": usuario["username"],
        "rol": usuario["rol"],
        "cliente_id": cliente_id,
        "cliente": cliente,
    }


@router.post("/registro", response_model=UsuarioActualSalida, status_code=201)
def registrar(datos: RegistroClienteEntrada):
    password = datos.password.get_secret_value()
    confirmacion = datos.confirmar_password.get_secret_value()
    if password != confirmacion:
        raise HTTPException(status_code=400, detail="Las contrasenas no coinciden")
    if len(password) < 8:
        raise HTTPException(
            status_code=400, detail="La contrasena debe tener al menos 8 caracteres"
        )
    if len(password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=400, detail="La contrasena excede el limite admitido"
        )

    cliente = datos.model_dump(
        include={"nombre", "telefono", "correo", "direccion"}
    )
    password_hash = encriptar_password(password)
    try:
        usuario_id, _ = repo.crear_cliente_con_usuario(
            cliente, datos.username, password_hash
        )
    except RegistroDuplicado:
        raise HTTPException(
            status_code=409,
            detail="No se pudo completar el registro con esos datos",
        )
    except EsquemaClienteNoMigrado as error:
        raise HTTPException(status_code=503, detail=str(error))

    usuario = repo.obtener_por_id(usuario_id)
    return _salida_usuario(usuario)


@router.post("/login", response_model=TokenSalida)
def login(formulario: OAuth2PasswordRequestForm = Depends()):
    usuario = repo.obtener_por_username(formulario.username)
    if (
        usuario is None
        or not usuario["activo"]
        or not verificar_password(formulario.password, usuario["password_hash"])
    ):
        raise HTTPException(status_code=401, detail="Usuario o contrasena incorrectos")
    token = crear_token(usuario["username"], usuario["rol"])
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me", response_model=UsuarioActualSalida)
def mi_cuenta(usuario=Depends(obtener_usuario_actual)):
    return _salida_usuario(usuario)
