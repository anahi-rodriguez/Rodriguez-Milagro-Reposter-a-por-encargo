from fastapi import Depends, FastAPI

from pathlib import Path

from fastapi.staticfiles import StaticFiles
from routers import auth, clientes, entregas, estados, ingredientes, pedidos, productos, receta, respaldos
from seguridad import obtener_usuario_actual, solo_admin, admin_para_escribir, admin_para_borrar
from routers import reportes
from contextlib import asynccontextmanager

from servicios.respaldo import HiloRespaldo

@asynccontextmanager
async def lifespan(app):
    hilo = HiloRespaldo(intervalo_segundos=300)
    hilo.start()
    yield
    hilo.detener()


app = FastAPI(title="Repostería por encargo", lifespan=lifespan)

protegido = [Depends(obtener_usuario_actual)]

app.include_router(auth.router)                                              # público
app.include_router(clientes.router, dependencies=[Depends(admin_para_borrar)])
app.include_router(pedidos.router, dependencies=[Depends(admin_para_borrar)])
app.include_router(estados.router, dependencies=[Depends(admin_para_borrar)])
app.include_router(entregas.router, dependencies=protegido)
app.include_router(productos.router, dependencies=[Depends(admin_para_escribir)])
app.include_router(ingredientes.router, dependencies=[Depends(admin_para_escribir)])
app.include_router(receta.router, dependencies=[Depends(admin_para_escribir)])
app.include_router(reportes.router, dependencies=[Depends(solo_admin)])
app.include_router(respaldos.router, dependencies=[Depends(solo_admin)])
app.mount("/app", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="dashboard")


@app.get("/")
def inicio():
    return {"mensaje": "API de Repostería por encargo funcionando"}