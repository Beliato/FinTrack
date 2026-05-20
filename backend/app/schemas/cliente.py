from pydantic import BaseModel

from app.schemas.usuario import UsuarioOut


class ClienteBase(BaseModel):
    pais: str | None = None
    celular: str | None = None
    instagram: str | None = None


class ClienteCreate(ClienteBase):
    email: str
    nombre: str
    password: str


class ClienteUpdate(ClienteBase):
    pass


class ClienteOut(ClienteBase):
    id: int
    usuario_id: int
    asesor_id: int
    usuario: UsuarioOut

    model_config = {"from_attributes": True}


class ClienteResumen(BaseModel):
    id: int
    nombre: str
    email: str
    pais: str | None

    model_config = {"from_attributes": True}
