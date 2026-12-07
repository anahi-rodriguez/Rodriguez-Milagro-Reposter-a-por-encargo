import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class ClienteEntrada(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    telefono: str = Field(min_length=1, max_length=32)
    correo: str | None = Field(default=None, max_length=254)
    direccion: str | None = Field(default=None, max_length=300)

    @field_validator("nombre", "telefono")
    @classmethod
    def texto_obligatorio(cls, valor):
        valor = valor.strip()
        if not valor:
            raise ValueError("El campo es obligatorio")
        return valor

    @field_validator("correo")
    @classmethod
    def correo_valido(cls, valor):
        if valor is None:
            return None
        valor = valor.strip().casefold()
        if not valor:
            return None
        if len(valor) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", valor):
            raise ValueError("El correo electronico no es valido")
        return valor


class ClienteSalida(ClienteEntrada):
    id: int


class RegistroClienteEntrada(ClienteEntrada):
    model_config = ConfigDict(extra="forbid")

    correo: str = Field(min_length=1, max_length=254)
    direccion: str = Field(min_length=1, max_length=300)
    username: str = Field(min_length=1, max_length=100)
    password: SecretStr = Field(min_length=1, max_length=72)
    confirmar_password: SecretStr = Field(min_length=1, max_length=72)

    @field_validator("username", "direccion")
    @classmethod
    def limpiar_campo_requerido(cls, valor):
        valor = valor.strip()
        if not valor:
            raise ValueError("El campo es obligatorio")
        return valor


class UsuarioActualSalida(BaseModel):
    id: int
    username: str
    rol: Literal["admin", "empleado", "cliente"]
    cliente_id: int | None = None
    cliente: ClienteSalida | None = None


class ProductoEntrada(BaseModel):
    nombre: str = Field(min_length=1)
    tipo: Literal["pastel", "cupcake", "galleta", "postre", "otro"]
    precio_base: float = Field(gt=0)
    dias_preparacion: int = Field(default=2, ge=1, le=30)


class ProductoSalida(ProductoEntrada):
    id: int


class ProductoCatalogoSalida(BaseModel):
    id: int
    nombre: str
    tipo: Literal["pastel", "cupcake", "galleta", "postre", "otro"]
    precio_base: float
    dias_preparacion: int


class IngredienteEntrada(BaseModel):
    nombre: str = Field(min_length=1)
    unidad: str = Field(min_length=1)
    existencia: float = Field(ge=0)


class IngredienteSalida(IngredienteEntrada):
    id: int


class RecetaEntrada(BaseModel):
    producto_id: int
    ingrediente_id: int
    cantidad: float = Field(gt=0)


class RecetaSalida(RecetaEntrada):
    id: int


class RecetaDetalleSalida(BaseModel):
    id: int
    ingrediente_id: int
    ingrediente: str
    unidad: str
    cantidad: float


class DetallePedidoEntrada(BaseModel):
    producto_id: int
    cantidad: int = Field(gt=0)
    personalizacion: str | None = None


class PedidoEntrada(BaseModel):
    cliente_id: int
    fecha_entrega: date
    direccion: str = Field(min_length=1)
    anticipo: float = Field(ge=0)
    detalles: list[DetallePedidoEntrada] = Field(min_length=1)


class DetallePedidoClienteEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    producto_id: int = Field(gt=0)
    cantidad: int = Field(gt=0)
    personalizacion: str | None = None


class PedidoClienteEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha_entrega: date
    direccion: str = Field(min_length=1, max_length=300)
    anticipo: float = Field(ge=0)
    detalles: list[DetallePedidoClienteEntrada] = Field(min_length=1)

    @field_validator("direccion")
    @classmethod
    def direccion_requerida(cls, valor):
        valor = valor.strip()
        if not valor:
            raise ValueError("La direccion es obligatoria")
        return valor


class PedidoActualizar(BaseModel):
    fecha_entrega: date
    direccion: str = Field(min_length=1)
    anticipo: float = Field(ge=0)


class DetallePedidoSalida(BaseModel):
    id: int
    producto_id: int
    producto: str
    cantidad: int
    precio_unitario: float
    personalizacion: str | None = None


class PedidoSalida(BaseModel):
    id: int
    cliente_id: int
    fecha_pedido: date
    fecha_entrega: date
    fecha_inicio_preparacion: date
    direccion: str
    anticipo: float
    total: float
    estado: str


class PedidoDetalleSalida(PedidoSalida):
    detalles: list[DetallePedidoSalida]


class PedidoClienteDetalleSalida(BaseModel):
    id: int
    producto_id: int
    producto: str
    cantidad: int
    precio_unitario: float
    personalizacion: str | None = None


class PedidoClienteSalida(BaseModel):
    id: int
    fecha_pedido: date
    fecha_entrega: date
    direccion: str
    anticipo: float
    total: float
    estado: str
    detalles: list[PedidoClienteDetalleSalida]


class IngredienteNecesarioSalida(BaseModel):
    ingrediente_id: int
    ingrediente: str
    unidad: str
    necesario: float
    existencia: float
    alcanza: bool


class EntregaSalida(BaseModel):
    id: int
    cliente: str
    telefono: str
    direccion: str
    fecha_entrega: date
    estado: str
    total: float
    anticipo: float
    saldo: float


class TokenSalida(BaseModel):
    access_token: str
    token_type: str
