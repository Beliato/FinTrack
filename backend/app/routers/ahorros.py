from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.ahorro import BolsilloAhorro, MovimientoAhorro
from app.models.cliente import Cliente
from app.models.usuario import Rol, Usuario
from app.schemas.ahorro import BolsilloCreate, BolsilloOut, LedgerOut, MovimientoCreate, MovimientoOut

router = APIRouter(prefix="/ahorros", tags=["ahorros"])


def _saldo(bolsillo: BolsilloAhorro, db: Session) -> float:
    result = db.query(func.sum(MovimientoAhorro.monto)).filter(
        MovimientoAhorro.bolsillo_id == bolsillo.id
    ).scalar()
    return float(result or 0)


def _check_acceso_cliente(cliente_id: int, current_user: Usuario, db: Session):
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.rol == Rol.CLIENTE and cliente.usuario_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")


@router.get("/{cliente_id}", response_model=list[BolsilloOut])
def listar_bolsillos(
    cliente_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _check_acceso_cliente(cliente_id, current_user, db)
    bolsillos = db.query(BolsilloAhorro).filter(BolsilloAhorro.cliente_id == cliente_id).all()
    return [BolsilloOut(id=b.id, nombre=b.nombre, moneda=b.moneda, saldo_actual=_saldo(b, db)) for b in bolsillos]


@router.post("/{cliente_id}", response_model=BolsilloOut, status_code=201)
def crear_bolsillo(
    cliente_id: int,
    body: BolsilloCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _check_acceso_cliente(cliente_id, current_user, db)
    bolsillo = BolsilloAhorro(cliente_id=cliente_id, nombre=body.nombre, moneda=body.moneda)
    db.add(bolsillo)
    db.commit()
    db.refresh(bolsillo)
    return BolsilloOut(id=bolsillo.id, nombre=bolsillo.nombre, moneda=bolsillo.moneda, saldo_actual=0.0)


@router.get("/bolsillo/{bolsillo_id}/movimientos", response_model=LedgerOut)
def listar_movimientos(
    bolsillo_id: int,
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(20, ge=1, le=100),
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bolsillo = db.query(BolsilloAhorro).filter(BolsilloAhorro.id == bolsillo_id).first()
    if not bolsillo:
        raise HTTPException(status_code=404, detail="Bolsillo no encontrado")
    _check_acceso_cliente(bolsillo.cliente_id, current_user, db)

    query = db.query(MovimientoAhorro).filter(MovimientoAhorro.bolsillo_id == bolsillo_id)
    if fecha_desde:
        query = query.filter(MovimientoAhorro.fecha >= fecha_desde)
    if fecha_hasta:
        query = query.filter(MovimientoAhorro.fecha <= fecha_hasta)

    total = query.count()
    movimientos = query.order_by(MovimientoAhorro.fecha.desc()).offset((pagina - 1) * por_pagina).limit(por_pagina).all()

    bolsillo_out = BolsilloOut(id=bolsillo.id, nombre=bolsillo.nombre, moneda=bolsillo.moneda, saldo_actual=_saldo(bolsillo, db))
    return LedgerOut(
        bolsillo=bolsillo_out,
        movimientos=movimientos,
        total_paginas=max(1, -(-total // por_pagina)),
        pagina=pagina,
    )


@router.post("/bolsillo/{bolsillo_id}/movimientos", response_model=MovimientoOut, status_code=201)
def crear_movimiento(
    bolsillo_id: int,
    body: MovimientoCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bolsillo = db.query(BolsilloAhorro).filter(BolsilloAhorro.id == bolsillo_id).first()
    if not bolsillo:
        raise HTTPException(status_code=404, detail="Bolsillo no encontrado")
    _check_acceso_cliente(bolsillo.cliente_id, current_user, db)
    mov = MovimientoAhorro(bolsillo_id=bolsillo_id, fecha=body.fecha, monto=body.monto, descripcion=body.descripcion)
    db.add(mov)
    db.commit()
    db.refresh(mov)
    return mov


@router.delete("/movimiento/{movimiento_id}", status_code=204)
def eliminar_movimiento(
    movimiento_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mov = db.query(MovimientoAhorro).filter(MovimientoAhorro.id == movimiento_id).first()
    if not mov:
        raise HTTPException(status_code=404, detail="Movimiento no encontrado")
    _check_acceso_cliente(mov.bolsillo.cliente_id, current_user, db)
    db.delete(mov)
    db.commit()
