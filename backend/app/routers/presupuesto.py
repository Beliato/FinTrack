import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user
from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto,
    Presupuesto, RubroPresupuesto, ValorMensual
)
from app.models.usuario import Usuario
from app.schemas.presupuesto import (
    MovimientoCreate, MovimientoOut, MovimientosPaginados, MovimientoUpdate,
    PresupuestoCreate, PresupuestoOut, ResumenAnual, ResumenMensual,
    RubroCreate, RubroOut, ValorMensualUpdate, ValorPresupuestadoUpdate,
)
from app.models.usuario import Moneda
from app.services.presupuesto_service import (
    CATEGORIAS_AHORRO, CATEGORIAS_INGRESO, PLANTILLA_PRESUPUESTO, calcular_resumen_anual,
)

router = APIRouter(prefix="/presupuesto", tags=["presupuesto"])


# ── Helpers de ownership ──────────────────────────────────────────────────────

def _get_rubro_or_404(rubro_id: int, db: Session) -> RubroPresupuesto:
    rubro = db.query(RubroPresupuesto).filter(RubroPresupuesto.id == rubro_id).first()
    if not rubro:
        raise HTTPException(status_code=404, detail="Rubro no encontrado")
    return rubro


def _get_categoria_or_404(categoria_id: int, db: Session) -> CategoriaPresupuesto:
    cat = db.query(CategoriaPresupuesto).filter(CategoriaPresupuesto.id == categoria_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    return cat


def _get_movimiento_or_404(movimiento_id: int, db: Session) -> MovimientoPresupuesto:
    mov = db.query(MovimientoPresupuesto).filter(MovimientoPresupuesto.id == movimiento_id).first()
    if not mov:
        raise HTTPException(status_code=404, detail="Movimiento no encontrado")
    return mov


def _cliente_id_de_rubro(rubro: RubroPresupuesto) -> int:
    return rubro.categoria.presupuesto.cliente_id


def _cliente_id_de_movimiento(mov: MovimientoPresupuesto) -> int:
    return mov.rubro.categoria.presupuesto.cliente_id


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/{cliente_id}/lista", response_model=list[PresupuestoOut])
def listar_presupuestos(
    cliente_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    return (
        db.query(Presupuesto)
        .filter(Presupuesto.cliente_id == cliente_id)
        .order_by(Presupuesto.anio.desc())
        .all()
    )


@router.get("/{cliente_id}/{anio}", response_model=PresupuestoOut)
def obtener_presupuesto(
    cliente_id: int,
    anio: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    return presupuesto


@router.put("/{cliente_id}/{anio}", response_model=PresupuestoOut, status_code=200)
def crear_o_actualizar_presupuesto(
    cliente_id: int,
    anio: int,
    body: PresupuestoCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)

    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()

    if presupuesto:
        for cat in presupuesto.categorias:
            db.delete(cat)
        db.flush()
    else:
        presupuesto = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=body.moneda)
        db.add(presupuesto)
        db.flush()

    for idx_cat, cat_input in enumerate(body.categorias):
        cat = CategoriaPresupuesto(
            presupuesto_id=presupuesto.id,
            nombre=cat_input.nombre,
            orden=idx_cat,
        )
        db.add(cat)
        db.flush()
        for idx_rub, rub_input in enumerate(cat_input.rubros):
            rub = RubroPresupuesto(
                categoria_id=cat.id,
                nombre=rub_input.nombre,
                orden=idx_rub,
            )
            db.add(rub)
            db.flush()
            for val in rub_input.valores:
                db.add(ValorMensual(
                    rubro_id=rub.id,
                    mes=val.mes,
                    presupuestado=val.presupuestado,
                    ejecutado=val.ejecutado,
                ))

    db.commit()
    db.refresh(presupuesto)
    return presupuesto


@router.post("/{cliente_id}/{anio}/desde-plantilla", response_model=PresupuestoOut, status_code=201)
def crear_desde_plantilla(
    cliente_id: int,
    anio: int,
    moneda: Moneda = Query(default=Moneda.CRC),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea un presupuesto con categorías y rubros predefinidos como punto de partida."""
    check_acceso_cliente(cliente_id, current_user, db)

    existente = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if existente:
        raise HTTPException(status_code=409, detail=f"Ya existe un presupuesto para {anio}")

    presupuesto = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=moneda)
    db.add(presupuesto)
    db.flush()

    for orden_cat, (nombre_cat, rubros) in enumerate(PLANTILLA_PRESUPUESTO):
        cat = CategoriaPresupuesto(
            presupuesto_id=presupuesto.id,
            nombre=nombre_cat,
            orden=orden_cat,
        )
        db.add(cat)
        db.flush()
        for orden_rub, nombre_rub in enumerate(rubros):
            db.add(RubroPresupuesto(categoria_id=cat.id, nombre=nombre_rub, orden=orden_rub))

    db.commit()
    db.refresh(presupuesto)
    return presupuesto


@router.patch("/ejecucion/{rubro_id}/{mes}", response_model=dict)
def actualizar_ejecucion(
    rubro_id: int,
    mes: int = Path(ge=1, le=12),
    body: ValorMensualUpdate = ...,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rubro = _get_rubro_or_404(rubro_id, db)
    check_acceso_cliente(_cliente_id_de_rubro(rubro), current_user, db)

    valor = db.query(ValorMensual).filter(
        ValorMensual.rubro_id == rubro_id,
        ValorMensual.mes == mes,
    ).first()
    if not valor:
        valor = ValorMensual(rubro_id=rubro_id, mes=mes, ejecutado=body.ejecutado)
        db.add(valor)
    else:
        valor.ejecutado = body.ejecutado
    db.commit()
    return {"ok": True, "ejecutado": body.ejecutado}


@router.patch("/presupuestado/{rubro_id}/{mes}", response_model=dict)
def actualizar_presupuestado(
    rubro_id: int,
    mes: int = Path(ge=1, le=12),
    body: ValorPresupuestadoUpdate = ...,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rubro = _get_rubro_or_404(rubro_id, db)
    check_acceso_cliente(_cliente_id_de_rubro(rubro), current_user, db)

    valor = db.query(ValorMensual).filter(
        ValorMensual.rubro_id == rubro_id,
        ValorMensual.mes == mes,
    ).first()
    if not valor:
        valor = ValorMensual(rubro_id=rubro_id, mes=mes, presupuestado=body.presupuestado)
        db.add(valor)
    else:
        valor.presupuestado = body.presupuestado
    db.commit()
    return {"ok": True, "presupuestado": body.presupuestado}


@router.post("/categoria/{categoria_id}/rubro", response_model=RubroOut, status_code=201)
def crear_rubro(
    categoria_id: int,
    body: RubroCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cat = _get_categoria_or_404(categoria_id, db)
    check_acceso_cliente(cat.presupuesto.cliente_id, current_user, db)

    max_orden = db.query(RubroPresupuesto).filter(
        RubroPresupuesto.categoria_id == categoria_id
    ).count()
    rubro = RubroPresupuesto(categoria_id=categoria_id, nombre=body.nombre, orden=max_orden)
    db.add(rubro)
    db.commit()
    db.refresh(rubro)
    return rubro


@router.delete("/rubro/{rubro_id}", status_code=204)
def eliminar_rubro(
    rubro_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rubro = _get_rubro_or_404(rubro_id, db)
    check_acceso_cliente(_cliente_id_de_rubro(rubro), current_user, db)
    db.delete(rubro)
    db.commit()


# ── Movimientos ────────────────────────────────────────────────────────────────

@router.post("/movimiento", response_model=MovimientoOut, status_code=201)
def crear_movimiento(
    body: MovimientoCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rubro = _get_rubro_or_404(body.rubro_id, db)
    check_acceso_cliente(_cliente_id_de_rubro(rubro), current_user, db)

    mov = MovimientoPresupuesto(
        rubro_id=body.rubro_id,
        mes=body.mes,
        tipo=body.tipo,
        monto=body.monto,
        descripcion=body.descripcion,
        fecha=body.fecha,
    )
    db.add(mov)
    db.flush()

    # Recalcular ejecutado como suma de todos los movimientos del rubro/mes
    total = db.query(func.sum(MovimientoPresupuesto.monto)).filter(
        MovimientoPresupuesto.rubro_id == body.rubro_id,
        MovimientoPresupuesto.mes == body.mes,
    ).scalar() or 0

    valor = db.query(ValorMensual).filter(
        ValorMensual.rubro_id == body.rubro_id,
        ValorMensual.mes == body.mes,
    ).first()
    if valor:
        valor.ejecutado = float(total)
    else:
        db.add(ValorMensual(rubro_id=body.rubro_id, mes=body.mes, ejecutado=float(total)))

    db.commit()
    db.refresh(mov)
    return mov


def _rubro_ids_de_presupuesto(cliente_id: int, anio: int, db: Session) -> list[int]:
    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    return [r.id for cat in presupuesto.categorias for r in cat.rubros]


@router.get("/{cliente_id}/{anio}/movimientos", response_model=MovimientosPaginados)
def listar_movimientos(
    cliente_id: int,
    anio: int,
    mes: int | None = Query(default=None, ge=1, le=12),
    search: str | None = Query(default=None, max_length=100),
    pagina: int = Query(default=1, ge=1),
    limite: int = Query(default=50, ge=1, le=200),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    rubro_ids = _rubro_ids_de_presupuesto(cliente_id, anio, db)

    q = db.query(MovimientoPresupuesto).filter(
        MovimientoPresupuesto.rubro_id.in_(rubro_ids)
    )
    if mes is not None:
        q = q.filter(MovimientoPresupuesto.mes == mes)
    if search:
        q = q.filter(MovimientoPresupuesto.descripcion.ilike(f"%{search}%"))

    total = q.count()
    items = (
        q.order_by(MovimientoPresupuesto.fecha.desc(), MovimientoPresupuesto.id.desc())
        .offset((pagina - 1) * limite)
        .limit(limite)
        .all()
    )
    import math
    return MovimientosPaginados(
        items=items,
        total=total,
        pagina=pagina,
        total_paginas=max(1, math.ceil(total / limite)),
    )


@router.get("/{cliente_id}/{anio}/movimientos/csv")
def exportar_movimientos_csv(
    cliente_id: int,
    anio: int,
    mes: int | None = Query(default=None, ge=1, le=12),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    rubro_ids = _rubro_ids_de_presupuesto(cliente_id, anio, db)

    q = db.query(MovimientoPresupuesto).filter(
        MovimientoPresupuesto.rubro_id.in_(rubro_ids)
    )
    if mes is not None:
        q = q.filter(MovimientoPresupuesto.mes == mes)

    movimientos = q.order_by(MovimientoPresupuesto.fecha.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "fecha", "mes", "tipo", "monto", "descripcion", "rubro_id"])
    for m in movimientos:
        writer.writerow([m.id, m.fecha, m.mes, m.tipo, m.monto, m.descripcion or "", m.rubro_id])

    output.seek(0)
    filename = f"movimientos_{anio}{f'_mes{mes}' if mes else ''}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.patch("/movimiento/{movimiento_id}", response_model=MovimientoOut)
def actualizar_movimiento(
    movimiento_id: int,
    body: MovimientoUpdate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mov = _get_movimiento_or_404(movimiento_id, db)
    check_acceso_cliente(_cliente_id_de_movimiento(mov), current_user, db)

    old_rubro_id, old_mes = mov.rubro_id, mov.mes

    if body.rubro_id is not None: mov.rubro_id = body.rubro_id
    if body.mes is not None: mov.mes = body.mes
    if body.tipo is not None: mov.tipo = body.tipo
    if body.monto is not None: mov.monto = body.monto
    if body.descripcion is not None: mov.descripcion = body.descripcion
    if body.fecha is not None: mov.fecha = body.fecha
    db.flush()

    # Recalcular ejecutado en los rubros/meses afectados
    for rubro_id, mes in {(old_rubro_id, old_mes), (mov.rubro_id, mov.mes)}:
        total = db.query(func.sum(MovimientoPresupuesto.monto)).filter(
            MovimientoPresupuesto.rubro_id == rubro_id,
            MovimientoPresupuesto.mes == mes,
        ).scalar() or 0
        valor = db.query(ValorMensual).filter(
            ValorMensual.rubro_id == rubro_id,
            ValorMensual.mes == mes,
        ).first()
        if valor:
            valor.ejecutado = float(total) if total else None
        elif float(total) > 0:
            db.add(ValorMensual(rubro_id=rubro_id, mes=mes, ejecutado=float(total)))

    db.commit()
    db.refresh(mov)
    return mov


@router.delete("/movimiento/{movimiento_id}", status_code=204)
def eliminar_movimiento(
    movimiento_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mov = _get_movimiento_or_404(movimiento_id, db)
    check_acceso_cliente(_cliente_id_de_movimiento(mov), current_user, db)

    rubro_id = mov.rubro_id
    mes = mov.mes
    db.delete(mov)
    db.flush()

    # Recalcular ejecutado sin este movimiento
    total = db.query(func.sum(MovimientoPresupuesto.monto)).filter(
        MovimientoPresupuesto.rubro_id == rubro_id,
        MovimientoPresupuesto.mes == mes,
    ).scalar() or 0

    valor = db.query(ValorMensual).filter(
        ValorMensual.rubro_id == rubro_id,
        ValorMensual.mes == mes,
    ).first()
    if valor:
        valor.ejecutado = float(total) if total else None
    db.commit()


@router.get("/{cliente_id}/{anio}/resumen", response_model=ResumenAnual)
def resumen_anual(
    cliente_id: int,
    anio: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")

    return calcular_resumen_anual(presupuesto)
