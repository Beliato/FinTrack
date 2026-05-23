from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models.usuario import Rol, Usuario

bearer = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> Usuario:
    token = credentials.credentials
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido")
    user = db.query(Usuario).filter(Usuario.id == int(payload.get("sub", 0))).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario no encontrado")
    return user


def require_asesor(current_user: Usuario = Depends(get_current_user)) -> Usuario:
    if current_user.rol != Rol.ASESOR:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Se requiere rol ASESOR")
    return current_user


def get_cliente_id(current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)) -> int:
    from app.models.cliente import Cliente
    if current_user.rol in (Rol.CLIENTE, Rol.INDEPENDIENTE):
        cliente = db.query(Cliente).filter(Cliente.usuario_id == current_user.id).first()
        if not cliente:
            raise HTTPException(status_code=404, detail="Perfil de cliente no encontrado")
        return cliente.id
    raise HTTPException(status_code=400, detail="Use el parámetro cliente_id para asesores")


def check_acceso_cliente(cliente_id: int, current_user: Usuario, db: Session) -> None:
    """
    Verifica que el usuario autenticado tiene acceso al cliente dado.
    - CLIENTE / INDEPENDIENTE: solo puede acceder a su propio perfil.
    - ASESOR: solo puede acceder a los clientes que le pertenecen.
    Lanza HTTPException 404 si el cliente no existe, 403 si no tiene acceso.
    """
    from app.models.cliente import Cliente
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.rol in (Rol.CLIENTE, Rol.INDEPENDIENTE) and cliente.usuario_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    if current_user.rol == Rol.ASESOR and cliente.asesor_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
