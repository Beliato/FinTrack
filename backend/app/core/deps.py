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
    if current_user.rol == Rol.CLIENTE:
        cliente = db.query(Cliente).filter(Cliente.usuario_id == current_user.id).first()
        if not cliente:
            raise HTTPException(status_code=404, detail="Perfil de cliente no encontrado")
        return cliente.id
    raise HTTPException(status_code=400, detail="Use el parámetro cliente_id para asesores")
