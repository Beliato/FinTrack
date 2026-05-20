from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user
from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto, NombreCategoria,
    Presupuesto, RubroPresupuesto, ValorMensual
)
from app.models.usuario import Usuario
from app.schemas.presupuesto import (
    MovimientoCreate, MovimientoOut, MovimientoUpdate,
    PresupuestoCreate, PresupuestoOut, ResumenAnual, ResumenMensual,
    RubroCreate, RubroOut, ValorMensualUpdate, ValorPresupuestadoUpdate,
)

router = APIRouter(prefix="/presupuesto", tags=["presupuesto"])

CATEGORIAS_INGRESO = {NombreCategoria.INGRESOS}
CATEGORIAS_AHORRO = {NombreCategoria.AHORROS_PROVISIONES}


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


@router.patch("/ejecucion/{rubro_id}/{mes}", response_model=dict)
def actualizar_ejecucion(
    rubro_id: int,
    mes: int,
    body: ValorMensualUpdate,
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
    mes: int,
    body: ValorPresupuestadoUpdate,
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


@router.get("/{cliente_id}/{anio}/movimientos", response_model=list[MovimientoOut])
def listar_movimientos(
    cliente_id: int,
    anio: int,
    mes: int | None = None,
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

    rubro_ids = [
        r.id
        for cat in presupuesto.categorias
        for r in cat.rubros
    ]

    q = db.query(MovimientoPresupuesto).filter(
        MovimientoPresupuesto.rubro_id.in_(rubro_ids)
    )
    if mes is not None:
        q = q.filter(MovimientoPresupuesto.mes == mes)

    return q.order_by(MovimientoPresupuesto.fecha.desc(), MovimientoPresupuesto.id.desc()).all()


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

    meses = []
    for mes in range(1, 13):
        total_ingresos = 0.0
        total_ahorros = 0.0
        total_gastos = 0.0

        for cat in presupuesto.categorias:
            total_cat = sum(
                float(v.ejecutado or v.presupuestado or 0)
                for r in cat.rubros
                for v in r.valores
                if v.mes == mes
            )
            if cat.nombre in CATEGORIAS_INGRESO:
                total_ingresos += total_cat
            elif cat.nombre in CATEGORIAS_AHORRO:
                total_ahorros += total_cat
            else:
                total_gastos += total_cat

        saldo = total_ingresos - total_ahorros - total_gastos
        estado = "SUPERAVIT" if saldo > 0 else ("DEFICIT" if saldo < 0 else "EQUILIBRIO")
        meses.append(ResumenMensual(
            mes=mes,
            total_ingresos=total_ingresos,
            total_ahorros=total_ahorros,
            total_gastos=total_gastos,
            saldo=saldo,
            estado=estado,
        ))

    return ResumenAnual(anio=anio, moneda=presupuesto.moneda, meses=meses)
