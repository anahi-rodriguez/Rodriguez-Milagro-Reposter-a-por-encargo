import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer

from repositorios.usuario_repositorio import UsuarioRepositorio

load_dotenv()

def cargar_clave_secreta() -> str:
    clave = os.getenv("CLAVE_SECRETA")
    if not clave or not clave.strip():
        raise RuntimeError(
            "Falta CLAVE_SECRETA. Configura una clave segura antes de iniciar."
        )
    if len(clave.encode("utf-8")) < 32:
        raise RuntimeError(
            "CLAVE_SECRETA debe tener al menos 32 bytes para HS256."
        )
    return clave


# El servicio falla al importar si no hay una clave configurada y suficiente.
CLAVE_SECRETA = cargar_clave_secreta()
ALGORITMO = "HS256"
MINUTOS_EXPIRACION = 60

esquema_oauth = OAuth2PasswordBearer(tokenUrl="/auth/login")
repo_usuarios = UsuarioRepositorio()


def encriptar_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def crear_token(username: str, rol: str) -> str:
    expira = datetime.now(timezone.utc) + timedelta(minutes=MINUTOS_EXPIRACION)
    datos = {"sub": username, "rol": rol, "exp": expira}
    return jwt.encode(datos, CLAVE_SECRETA, algorithm=ALGORITMO)


def obtener_usuario_actual(token: str = Depends(esquema_oauth)):
    error = HTTPException(
        status_code=401,
        detail="Token invalido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        datos = jwt.decode(token, CLAVE_SECRETA, algorithms=[ALGORITMO])
    except jwt.PyJWTError:
        raise error

    usuario = repo_usuarios.obtener_por_username(datos.get("sub"))
    if usuario is None or not usuario["activo"]:
        raise error
    return usuario


def _prohibido():
    return HTTPException(status_code=403, detail="No tienes permiso para esta accion")


def solo_admin(usuario=Depends(obtener_usuario_actual)):
    if usuario["rol"] != "admin":
        raise _prohibido()
    return usuario


def solo_personal(usuario=Depends(obtener_usuario_actual)):
    if usuario["rol"] not in ("admin", "empleado"):
        raise _prohibido()
    return usuario


def solo_cliente(usuario=Depends(obtener_usuario_actual)):
    if usuario["rol"] != "cliente":
        raise _prohibido()
    return usuario


def admin_para_escribir(request: Request, usuario=Depends(obtener_usuario_actual)):
    if usuario["rol"] == "cliente":
        raise _prohibido()
    if request.method != "GET" and usuario["rol"] != "admin":
        raise _prohibido()
    return usuario


def admin_para_borrar(request: Request, usuario=Depends(obtener_usuario_actual)):
    if usuario["rol"] == "cliente":
        raise _prohibido()
    if request.method == "DELETE" and usuario["rol"] != "admin":
        raise _prohibido()
    return usuario
