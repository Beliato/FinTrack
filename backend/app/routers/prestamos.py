from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.cliente import Cliente
from app.models.prestamo import Prestamo
from app.models.usuario import Rol, Usuario
from app.schemas.prestamo import PrestamoCreate, PrestamoOut, PrestamoUpdate

router = APIRouter(prefix="/prestamos", tags=["prestamos"])


def _check(cliente_id: int, current_user: Usuario, db: Session):
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.rol == Rol.CLIENTE and cliente.usuario_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")


@router.get("/{cliente_id}", response_model=list[PrestamoOut])
def listar(cliente_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    _check(cliente_id, current_user, db)
    return db.query(Prestamo).filter(Prestamo.cliente_id == cliente_id).all()


@router.post("/{cliente_id}", response_model=PrestamoOut, status_code=201)
def crear(cliente_id: int, body: PrestamoCreate, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    _check(cliente_id, current_user, db)
    p = Prestamo(cliente_id=cliente_id, **body.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.put("/{prestamo_id}", response_model=PrestamoOut)
def actualizar(prestamo_id: int, body: PrestamoUpdate, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Prestamo).filter(Prestamo.id == prestamo_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    _check(p.cliente_id, current_user, db)
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


@router.delete("/{prestamo_id}", status_code=204)
def eliminar(prestamo_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Prestamo).filter(Prestamo.id == prestamo_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    _check(p.cliente_id, current_user, db)
    db.delete(p)
    db.commit()
