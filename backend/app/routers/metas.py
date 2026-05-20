from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.ahorro import MovimientoAhorro
from app.models.cliente import Cliente
from app.models.meta import Meta
from app.models.presupuesto import MovimientoPresupuesto
from app.models.usuario import Rol, Usuario
from app.schemas.meta import MetaCreate, MetaOut, MetaUpdate

router = APIRouter(prefix="/metas", tags=["metas"])


def _check(cliente_id: int, current_user: Usuario, db: Session):
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.rol == Rol.CLIENTE and cliente.usuario_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")


def _to_out(meta: Meta, db: Session) -> MetaOut:
    saldo = None
    if meta.bolsillo_id:
        saldo = float(
            db.query(func.sum(MovimientoAhorro.monto))
            .filter(MovimientoAhorro.bolsillo_id == meta.bolsillo_id)
            .scalar() or 0
        )

    acumulado_rubro = None
    rubro_nombre = None
    if meta.rubro_id:
        acumulado_rubro = float(
            db.query(func.sum(MovimientoPresupuesto.monto))
            .filter(MovimientoPresupuesto.rubro_id == meta.rubro_id)
            .scalar() or 0
        )
        if meta.rubro:
            rubro_nombre = meta.rubro.nombre

    return MetaOut(**{
        **meta.__dict__,
        "saldo_bolsillo": saldo,
        "acumulado_rubro": acumulado_rubro,
        "rubro_nombre": rubro_nombre,
    })


@router.get("/{cliente_id}", response_model=list[MetaOut])
def listar(cliente_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    _check(cliente_id, current_user, db)
    metas = db.query(Meta).filter(Meta.cliente_id == cliente_id).all()
    return [_to_out(m, db) for m in metas]


@router.post("/{cliente_id}", response_model=MetaOut, status_code=201)
def crear(cliente_id: int, body: MetaCreate, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    _check(cliente_id, current_user, db)
    meta = Meta(cliente_id=cliente_id, **body.model_dump())
    db.add(meta)
    db.commit()
    db.refresh(meta)
    return _to_out(meta, db)


@router.put("/{meta_id}", response_model=MetaOut)
def actualizar(meta_id: int, body: MetaUpdate, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    meta = db.query(Meta).filter(Meta.id == meta_id).first()
    if not meta:
        raise HTTPException(status_code=404, detail="Meta no encontrada")
    _check(meta.cliente_id, current_user, db)
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(meta, k, v)
    db.commit()
    db.refresh(meta)
    return _to_out(meta, db)


@router.delete("/{meta_id}", status_code=204)
def eliminar(meta_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    meta = db.query(Meta).filter(Meta.id == meta_id).first()
    if not meta:
        raise HTTPException(status_code=404, detail="Meta no encontrada")
    _check(meta.cliente_id, current_user, db)
    db.delete(meta)
    db.commit()
