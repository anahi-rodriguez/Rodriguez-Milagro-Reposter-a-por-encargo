from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from routers import (
    auth,
    catalogo,
    clientes,
    entregas,
    estados,
    ingredientes,
    pedidos,
    pedidos_cliente,
    productos,
    receta,
    respaldos,
    reportes,
)
from seguridad import admin_para_borrar, admin_para_escribir, solo_admin, solo_personal
from servicios.respaldo import HiloRespaldo


@asynccontextmanager
async def lifespan(app):
    hilo = HiloRespaldo(intervalo_segundos=300)
    hilo.start()
    yield
    hilo.detener()


app = FastAPI(title="Reposteria por encargo", lifespan=lifespan)

app.include_router(auth.router)  # login y registro publicos; /me exige token
app.include_router(catalogo.router)
app.include_router(clientes.router)
app.include_router(pedidos.router, dependencies=[Depends(admin_para_borrar)])
app.include_router(pedidos_cliente.router)
app.include_router(estados.router, dependencies=[Depends(admin_para_borrar)])
app.include_router(entregas.router, dependencies=[Depends(solo_personal)])
app.include_router(productos.router, dependencies=[Depends(admin_para_escribir)])
app.include_router(ingredientes.router, dependencies=[Depends(admin_para_escribir)])
app.include_router(receta.router, dependencies=[Depends(admin_para_escribir)])
app.include_router(reportes.router, dependencies=[Depends(solo_admin)])
app.include_router(respaldos.router, dependencies=[Depends(solo_admin)])
@app.get("/tienda", include_in_schema=False)
def tienda_publica():
    return FileResponse(Path(__file__).parent / "static" / "tienda.html")


app.mount(
    "/app",
    StaticFiles(directory=Path(__file__).parent / "static", html=True),
    name="dashboard",
)


@app.get("/")
def inicio():
    return {"mensaje": "API de Reposteria por encargo funcionando"}
