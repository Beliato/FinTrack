from fastapi import APIRouter, Depends, HTTPException, Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.models.cliente import Cliente
from app.models.usuario import Rol, Usuario
from app.schemas.usuario import LoginRequest, TokenResponse, UsuarioOut, UsuarioUpdateMe

router = APIRouter(prefix="/auth", tags=["auth"])
limiter = Limiter(key_func=get_remote_address)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
def login(request: Request, body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(Usuario).filter(Usuario.email == body.email).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales incorrectas")
    # Solo incluir sub y rol en el token — sin datos personales
    token = create_access_token({"sub": str(user.id), "rol": user.rol})
    return TokenResponse(access_token=token, usuario=UsuarioOut.model_validate(user))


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
    if current_user.rol != Rol.CLIENTE:
        raise HTTPException(status_code=403, detail="Solo disponible para clientes")
    cliente = db.query(Cliente).filter(Cliente.usuario_id == current_user.id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Perfil de cliente no encontrado")
    return {"id": cliente.id, "nombre": current_user.nombre}
