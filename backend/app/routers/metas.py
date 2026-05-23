from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user
from app.models.ahorro import MovimientoAhorro
from app.models.meta import Meta
from app.models.presupuesto import MovimientoPresupuesto
from app.models.usuario import Usuario
from app.schemas.meta import MetaCreate, MetaOut, MetaUpdate

router = APIRouter(prefix="/metas", tags=["metas"])


def _build_out(
    meta: Meta,
    saldos_bolsillo: dict[int, float],
    acumulados_rubro: dict[int, float],
) -> MetaOut:
    """Construye MetaOut usando dicts precalculados para evitar N+1."""
    saldo = saldos_bolsillo.get(meta.bolsillo_id) if meta.bolsillo_id else None
    acumulado_rubro = acumulados_rubro.get(meta.rubro_id) if meta.rubro_id else None
    rubro_nombre = meta.rubro.nombre if meta.rubro_id and meta.rubro else None
    return MetaOut(**{
        **meta.__dict__,
        "saldo_bolsillo": saldo,
        "acumulado_rubro": acumulado_rubro,
        "rubro_nombre": rubro_nombre,
    })


def _fetch_aggregates(
    metas: list[Meta], db: Session
) -> tuple[dict[int, float], dict[int, float]]:
    """
    Devuelve (saldos_bolsillo, acumulados_rubro) como dicts {id: suma}.
    Hace exactamente 2 queries independientemente del número de metas.
    """
    bolsillo_ids = [m.bolsillo_id for m in metas if m.bolsillo_id]
    rubro_ids = [m.rubro_id for m in metas if m.rubro_id]

    saldos: dict[int, float] = {}
    if bolsillo_ids:
        rows = (
            db.query(MovimientoAhorro.bolsillo_id, func.sum(MovimientoAhorro.monto))
            .filter(MovimientoAhorro.bolsillo_id.in_(bolsillo_ids))
            .group_by(MovimientoAhorro.bolsillo_id)
            .all()
        )
        saldos = {bid: float(total or 0) for bid, total in rows}

    acumulados: dict[int, float] = {}
    if rubro_ids:
        rows = (
            db.query(MovimientoPresupuesto.rubro_id, func.sum(MovimientoPresupuesto.monto))
            .filter(MovimientoPresupuesto.rubro_id.in_(rubro_ids))
            .group_by(MovimientoPresupuesto.rubro_id)
            .all()
        )
        acumulados = {rid: float(total or 0) for rid, total in rows}

    return saldos, acumulados


@router.get("/{cliente_id}", response_model=list[MetaOut])
def listar(cliente_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    check_acceso_cliente(cliente_id, current_user, db)
    metas = db.query(Meta).filter(Meta.cliente_id == cliente_id).all()
    saldos, acumulados = _fetch_aggregates(metas, db)
    return [_build_out(m, saldos, acumulados) for m in metas]


@router.post("/{cliente_id}", response_model=MetaOut, status_code=201)
def crear(cliente_id: int, body: MetaCreate, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    check_acceso_cliente(cliente_id, current_user, db)
    meta = Meta(cliente_id=cliente_id, **body.model_dump())
    db.add(meta)
    db.commit()
    db.refresh(meta)
    saldos, acumulados = _fetch_aggregates([meta], db)
    return _build_out(meta, saldos, acumulados)


@router.put("/{meta_id}", response_model=MetaOut)
def actualizar(meta_id: int, body: MetaUpdate, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    meta = db.query(Meta).filter(Meta.id == meta_id).first()
    if not meta:
        raise HTTPException(status_code=404, detail="Meta no encontrada")
    check_acceso_cliente(meta.cliente_id, current_user, db)
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(meta, k, v)
    db.commit()
    db.refresh(meta)
    saldos, acumulados = _fetch_aggregates([meta], db)
    return _build_out(meta, saldos, acumulados)


@router.delete("/{meta_id}", status_code=204)
def eliminar(meta_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    meta = db.query(Meta).filter(Meta.id == meta_id).first()
    if not meta:
        raise HTTPException(status_code=404, detail="Meta no encontrada")
    check_acceso_cliente(meta.cliente_id, current_user, db)
    db.delete(meta)
    db.commit()
