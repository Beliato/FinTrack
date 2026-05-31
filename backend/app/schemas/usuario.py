from pydantic import BaseModel, EmailStr

from app.models.usuario import ModoMultimoneda, Moneda, Rol


class UsuarioOut(BaseModel):
    id: int
    email: str
    nombre: str
    rol: Rol
    moneda_preferida: Moneda
    modo_multimoneda: ModoMultimoneda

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


class UsuarioUpdateMe(BaseModel):
    nombre: str | None = None
    email: EmailStr | None = None
    moneda_preferida: Moneda | None = None
    modo_multimoneda: ModoMultimoneda | None = None
    password_actual: str | None = None
    nueva_password: str | None = None


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    nombre: str
    moneda_preferida: Moneda = Moneda.CRC


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    nueva_password: str


class RecurrenciaCustomOut(BaseModel):
    id: int
    nombre: str
    dias: int | None = None

    model_config = {"from_attributes": True}


class RecurrenciaCustomCreate(BaseModel):
    nombre: str
    dias: int | None = None  # Intervalo en días (opcional)
