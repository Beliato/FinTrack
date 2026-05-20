from pydantic import BaseModel, EmailStr

from app.models.usuario import Moneda, Rol


class UsuarioOut(BaseModel):
    id: int
    email: str
    nombre: str
    rol: Rol
    moneda_preferida: Moneda

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioOut


class UsuarioCreate(BaseModel):
    email: EmailStr
    password: str
    nombre: str
    rol: Rol = Rol.CLIENTE
    moneda_preferida: Moneda = Moneda.CRC


class UsuarioUpdate(BaseModel):
    nombre: str | None = None
    moneda_preferida: Moneda | None = None
