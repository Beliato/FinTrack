import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.models.cliente import Cliente
from app.models.reset_token import ResetToken
from app.models.usuario import RecurrenciaCustom, Rol, Usuario
from app.schemas.usuario import (
    ForgotPasswordRequest,
    LoginRequest,
    RecurrenciaCustomCreate,
    RecurrenciaCustomOut,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UsuarioOut,
    UsuarioUpdateMe,
)
from app.services import email_service

router = APIRouter(prefix="/auth", tags=["auth"])
limiter = Limiter(key_func=get_remote_address)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
def login(request: Request, body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(Usuario).filter(Usuario.email == body.email).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales incorrectas")
    token = create_access_token({"sub": str(user.id), "rol": user.rol})
    return TokenResponse(access_token=token, usuario=UsuarioOut.model_validate(user))


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(request: Request, body: RegisterRequest, db: Session = Depends(get_db)):
    """Registro de usuario independiente (self-service, sin asesor)."""
    if not settings.ALLOW_SELF_REGISTRATION:
        raise HTTPException(status_code=403, detail="El registro de nuevas cuentas está deshabilitado")
    if db.query(Usuario).filter(Usuario.email == body.email).first():
        raise HTTPException(status_code=400, detail="Email ya registrado")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="La contraseña debe tener al menos 6 caracteres")

    user = Usuario(
        email=body.email,
        hashed_password=hash_password(body.password),
        nombre=body.nombre,
        rol=Rol.INDEPENDIENTE,
        moneda_preferida=body.moneda_preferida,
    )
    db.add(user)
    db.flush()

    # Auto-crear registro de cliente sin asesor
    cliente = Cliente(usuario_id=user.id, asesor_id=None)
    db.add(cliente)
    db.commit()
    db.refresh(user)

    # Email de bienvenida (no bloqueante)
    try:
        import asyncio
        asyncio.create_task(email_service.enviar_bienvenida(user.email, user.nombre))
    except Exception:
        pass

    token = create_access_token({"sub": str(user.id), "rol": user.rol})
    return TokenResponse(access_token=token, usuario=UsuarioOut.model_validate(user))


@router.post("/forgot-password", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")
async def forgot_password(request: Request, body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Solicita restablecimiento de contraseña. Siempre responde 204 para no revelar si el email existe."""
    user = db.query(Usuario).filter(Usuario.email == body.email).first()
    if not user:
        return  # Respuesta deliberadamente vaga

    # Invalidar tokens previos del usuario
    db.query(ResetToken).filter(
        ResetToken.usuario_id == user.id,
        ResetToken.usado == False,  # noqa: E712
    ).update({"usado": True})

    token_str = secrets.token_urlsafe(32)
    reset_token = ResetToken(
        token=token_str,
        usuario_id=user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    db.add(reset_token)
    db.commit()

    await email_service.enviar_reset_password(user.email, user.nombre, token_str)


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")
def reset_password(request: Request, body: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Aplica la nueva contraseña usando el token recibido por email."""
    reset_token = db.query(ResetToken).filter(ResetToken.token == body.token).first()

    if not reset_token:
        raise HTTPException(status_code=400, detail="Token inválido o expirado")
    if reset_token.usado:
        raise HTTPException(status_code=400, detail="Este enlace ya fue utilizado")
    if reset_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="El enlace expiró. Solicitá uno nuevo.")
    if len(body.nueva_password) < 6:
        raise HTTPException(status_code=400, detail="La contraseña debe tener al menos 6 caracteres")

    user = reset_token.usuario
    user.hashed_password = hash_password(body.nueva_password)
    reset_token.usado = True
    db.commit()


@router.get("/me", response_model=UsuarioOut)
def me(current_user: Usuario = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UsuarioOut)
def actualizar_perfil(
    body: UsuarioUpdateMe,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.email and body.email != current_user.email:
        existe = db.query(Usuario).filter(Usuario.email == body.email).first()
        if existe:
            raise HTTPException(status_code=400, detail="Email ya registrado")
        current_user.email = body.email

    if body.nombre:
        current_user.nombre = body.nombre

    if body.moneda_preferida:
        current_user.moneda_preferida = body.moneda_preferida

    if body.modo_multimoneda:
        current_user.modo_multimoneda = body.modo_multimoneda

    if body.nueva_password:
        if not body.password_actual:
            raise HTTPException(status_code=400, detail="Debés ingresar tu contraseña actual")
        if not verify_password(body.password_actual, current_user.hashed_password):
            raise HTTPException(status_code=400, detail="Contraseña actual incorrecta")
        if len(body.nueva_password) < 6:
            raise HTTPException(status_code=400, detail="La nueva contraseña debe tener al menos 6 caracteres")
        current_user.hashed_password = hash_password(body.nueva_password)

    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me/cliente")
def me_cliente(
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.rol not in (Rol.CLIENTE, Rol.INDEPENDIENTE):
        raise HTTPException(status_code=403, detail="Solo disponible para clientes")
    cliente = db.query(Cliente).filter(Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Perfil de cliente no encontrado")
    return {"id": cliente.id, "nombre": current_user.nombre}


# ── Recurrencias custom ────────────────────────────────────────────────────────

@router.get("/me/recurrencias", response_model=list[RecurrenciaCustomOut])
def listar_recurrencias(current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(RecurrenciaCustom).filter(RecurrenciaCustom.usuario_id == current_user.id).all()


@router.post("/me/recurrencias", response_model=RecurrenciaCustomOut, status_code=201)
def crear_recurrencia(
    body: RecurrenciaCustomCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nombre = body.nombre.strip()
    if not nombre:
        raise HTTPException(status_code=400, detail="El nombre no puede estar vacío")
    if len(nombre) > 100:
        raise HTTPException(status_code=400, detail="El nombre no puede superar 100 caracteres")
    existe = db.query(RecurrenciaCustom).filter(
        RecurrenciaCustom.usuario_id == current_user.id,
        RecurrenciaCustom.nombre == nombre,
    ).first()
    if existe:
        raise HTTPException(status_code=409, detail="Ya existe una recurrencia con ese nombre")
    if body.dias is not None and body.dias < 1:
        raise HTTPException(status_code=400, detail="Los días deben ser un número positivo")
    rec = RecurrenciaCustom(usuario_id=current_user.id, nombre=nombre, dias=body.dias)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/me/recurrencias/{recurrencia_id}", status_code=204)
def eliminar_recurrencia(
    recurrencia_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(RecurrenciaCustom).filter(
        RecurrenciaCustom.id == recurrencia_id,
        RecurrenciaCustom.usuario_id == current_user.id,
    ).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recurrencia no encontrada")
    db.delete(rec)
    db.commit()
