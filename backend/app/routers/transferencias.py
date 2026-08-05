"""
Plan de transferencias / pagos del mes.

Capa de ejecución sobre el presupuesto: cuentas, ruteo por rubro y un checklist
mensual donde se marca lo efectuado y se registra el monto real. El monto real
se materializa como un MovimientoPresupuesto sobre el rubro del plan, así el
`ejecutado` se recalcula con la maquinaria existente (una sola fuente de verdad).
"""
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user
from app.models.presupuesto import (
    MovimientoPresupuesto, Presupuesto, RubroPresupuesto, TipoMovimiento, ValorMensual,
)
from app.models.transferencia import (
    CuentaFinanciera, EjecucionTransferencia, PlanTransferencia, TipoCuenta,
)
from app.models.usuario import Moneda, Usuario
from app.routers.presupuesto import _recalcular_ejecutado

router = APIRouter(prefix="/transferencias", tags=["transferencias"])


# ── Schemas ────────────────────────────────────────────────────────────────────

class CuentaCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    tipo: TipoCuenta = TipoCuenta.CORRIENTE
    moneda: Moneda = Moneda.CRC
    ingreso_mensual: float | None = None


class CuentaUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=255)
    tipo: TipoCuenta | None = None
    moneda: Moneda | None = None
    ingreso_mensual: float | None = None
    activo: bool | None = None


class CuentaOut(BaseModel):
    id: int
    nombre: str
    tipo: TipoCuenta
    moneda: Moneda
    ingreso_mensual: float | None
    activo: bool

    model_config = {"from_attributes": True}


class FondeoCuenta(BaseModel):
    cuenta_id: int | None
    cuenta_nombre: str
    ingreso: float
    total_presupuestado: float
    total_real: float
    # ingreso - lo planificado / lo realmente ejecutado del mes
    saldo_planificado: float
    saldo_real: float


class FondeoMes(BaseModel):
    cuentas: list[FondeoCuenta]
    total_ingreso: float
    total_presupuestado: float
    total_real: float
    saldo_neto_planificado: float
    saldo_neto_real: float


class PlanUpsert(BaseModel):
    cuenta_origen_id: int | None = None
    cuenta_destino_id: int | None = None
    dia_pago: int | None = Field(default=None, ge=1, le=31)
    # None → el backend deriva un default según el tipo de la cuenta destino.
    cuenta_como_gasto: bool | None = None


class EjecucionPatch(BaseModel):
    efectuada: bool | None = None
    monto_real: float | None = None
    fecha_efectuada: date | None = None


class FilaTransferencia(BaseModel):
    plan_id: int
    rubro_id: int
    rubro_nombre: str
    categoria: str
    cuenta_origen_id: int | None
    cuenta_origen_nombre: str | None
    cuenta_destino_id: int | None
    cuenta_destino_nombre: str | None
    dia_pago: int | None
    cuenta_como_gasto: bool
    presupuestado: float
    efectuada: bool
    monto_real: float | None
    diferencia: float | None


# ── Helpers ────────────────────────────────────────────────────────────────────

def _get_cuenta_del_cliente(cuenta_id: int, cliente_id: int, db: Session) -> CuentaFinanciera:
    cuenta = db.query(CuentaFinanciera).filter(CuentaFinanciera.id == cuenta_id).first()
    if not cuenta:
        raise HTTPException(404, "Cuenta no encontrada")
    if cuenta.cliente_id != cliente_id:
        raise HTTPException(403, "La cuenta no pertenece a este cliente")
    return cuenta


def _cliente_id_de_plan(plan: PlanTransferencia) -> int:
    return plan.rubro.categoria.presupuesto.cliente_id


# Default inteligente: un destino que es cuenta propia o de ahorro se asume
# "solo movimiento de dinero" (no gasto); pago directo / tarjeta / efectivo sí.
_TIPOS_NO_GASTO = {TipoCuenta.PLANILLA, TipoCuenta.CORRIENTE, TipoCuenta.AHORRO}


def _default_cuenta_como_gasto(destino: CuentaFinanciera | None) -> bool:
    if destino is None:
        return True
    return destino.tipo not in _TIPOS_NO_GASTO


def _valor_mes(rubro: RubroPresupuesto, mes: int) -> ValorMensual | None:
    for v in rubro.valores:
        if v.mes == mes:
            return v
    return None


# ── Cuentas (CRUD) ──────────────────────────────────────────────────────────────

@router.get("/{cliente_id}/cuentas", response_model=list[CuentaOut])
def listar_cuentas(
    cliente_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    return (
        db.query(CuentaFinanciera)
        .filter(CuentaFinanciera.cliente_id == cliente_id)
        .order_by(CuentaFinanciera.nombre)
        .all()
    )


@router.post("/{cliente_id}/cuentas", response_model=CuentaOut, status_code=201)
def crear_cuenta(
    cliente_id: int,
    body: CuentaCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    cuenta = CuentaFinanciera(
        cliente_id=cliente_id, nombre=body.nombre, tipo=body.tipo, moneda=body.moneda,
        ingreso_mensual=body.ingreso_mensual,
    )
    db.add(cuenta)
    db.commit()
    db.refresh(cuenta)
    return cuenta


@router.put("/{cliente_id}/cuentas/{cuenta_id}", response_model=CuentaOut)
def actualizar_cuenta(
    cliente_id: int,
    cuenta_id: int,
    body: CuentaUpdate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    cuenta = _get_cuenta_del_cliente(cuenta_id, cliente_id, db)
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(cuenta, field, val)
    db.commit()
    db.refresh(cuenta)
    return cuenta


@router.delete("/{cliente_id}/cuentas/{cuenta_id}", status_code=204)
def eliminar_cuenta(
    cliente_id: int,
    cuenta_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    cuenta = _get_cuenta_del_cliente(cuenta_id, cliente_id, db)
    referenciada = db.query(PlanTransferencia).filter(
        (PlanTransferencia.cuenta_origen_id == cuenta_id)
        | (PlanTransferencia.cuenta_destino_id == cuenta_id)
    ).first()
    if referenciada:
        raise HTTPException(
            409, "La cuenta está en uso por uno o más rubros. Quítala de esos rubros antes de eliminarla."
        )
    db.delete(cuenta)
    db.commit()


# ── Ruteo por rubro ─────────────────────────────────────────────────────────────

@router.put("/{cliente_id}/plan/{rubro_id}", response_model=dict)
def upsert_plan(
    cliente_id: int,
    rubro_id: int,
    body: PlanUpsert,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea o actualiza el ruteo (origen→destino + día de pago) de un rubro."""
    check_acceso_cliente(cliente_id, current_user, db)

    rubro = db.query(RubroPresupuesto).filter(RubroPresupuesto.id == rubro_id).first()
    if not rubro:
        raise HTTPException(404, "Rubro no encontrado")
    if rubro.categoria.presupuesto.cliente_id != cliente_id:
        raise HTTPException(403, "El rubro no pertenece a este cliente")

    # Las cuentas referenciadas deben pertenecer al cliente.
    for cuenta_id in (body.cuenta_origen_id, body.cuenta_destino_id):
        if cuenta_id is not None:
            _get_cuenta_del_cliente(cuenta_id, cliente_id, db)

    destino = (
        db.query(CuentaFinanciera).filter(CuentaFinanciera.id == body.cuenta_destino_id).first()
        if body.cuenta_destino_id is not None else None
    )

    plan = db.query(PlanTransferencia).filter(PlanTransferencia.rubro_id == rubro_id).first()
    es_nuevo = plan is None
    flag_anterior = None if es_nuevo else plan.cuenta_como_gasto
    if es_nuevo:
        plan = PlanTransferencia(rubro_id=rubro_id)
        db.add(plan)

    plan.cuenta_origen_id = body.cuenta_origen_id
    plan.cuenta_destino_id = body.cuenta_destino_id
    plan.dia_pago = body.dia_pago
    if body.cuenta_como_gasto is not None:
        plan.cuenta_como_gasto = body.cuenta_como_gasto
    elif es_nuevo:
        plan.cuenta_como_gasto = _default_cuenta_como_gasto(destino)
    db.flush()

    # Si cambió si cuenta o no como gasto, re-sincronizar los movimientos de las
    # ejecuciones ya registradas (crear los que ahora sí cuentan, borrar los que
    # ya no) y recalcular el ejecutado afectado.
    if not es_nuevo and flag_anterior != plan.cuenta_como_gasto:
        for e in plan.ejecuciones:
            _sincronizar_movimiento(e, plan.rubro_id, e.anio, e.mes, plan.dia_pago, plan.cuenta_como_gasto, db)
            _recalcular_ejecutado(plan.rubro_id, e.mes, db)

    db.commit()
    db.refresh(plan)
    return {"ok": True, "plan_id": plan.id, "cuenta_como_gasto": plan.cuenta_como_gasto}


# ── Checklist mensual ───────────────────────────────────────────────────────────

@router.get("/{cliente_id}/{anio}/{mes}", response_model=list[FilaTransferencia])
def checklist_mes(
    cliente_id: int,
    anio: int,
    mes: int = Path(ge=1, le=12),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Filas del mes (un rubro con plan = una fila), con presupuestado, estado de
    ejecución y monto real. El frontend las agrupa por cuenta origen."""
    check_acceso_cliente(cliente_id, current_user, db)

    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id, Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        return []

    filas: list[FilaTransferencia] = []
    for cat in presupuesto.categorias:
        for rubro in cat.rubros:
            if rubro.oculto:
                continue
            plan = db.query(PlanTransferencia).filter(
                PlanTransferencia.rubro_id == rubro.id, PlanTransferencia.activo.is_(True),
            ).first()
            if plan is None:
                continue

            valor = _valor_mes(rubro, mes)
            presupuestado = float(valor.presupuestado) if valor and valor.presupuestado is not None else 0.0

            ejec = db.query(EjecucionTransferencia).filter(
                EjecucionTransferencia.plan_id == plan.id,
                EjecucionTransferencia.anio == anio,
                EjecucionTransferencia.mes == mes,
            ).first()
            monto_real = float(ejec.monto_real) if ejec and ejec.monto_real is not None else None
            diferencia = round(presupuestado - monto_real, 2) if monto_real is not None else None

            filas.append(FilaTransferencia(
                plan_id=plan.id,
                rubro_id=rubro.id,
                rubro_nombre=rubro.nombre,
                categoria=cat.nombre.value if hasattr(cat.nombre, "value") else cat.nombre,
                cuenta_origen_id=plan.cuenta_origen_id,
                cuenta_origen_nombre=plan.cuenta_origen.nombre if plan.cuenta_origen else None,
                cuenta_destino_id=plan.cuenta_destino_id,
                cuenta_destino_nombre=plan.cuenta_destino.nombre if plan.cuenta_destino else None,
                dia_pago=plan.dia_pago,
                cuenta_como_gasto=plan.cuenta_como_gasto,
                presupuestado=round(presupuestado, 2),
                efectuada=bool(ejec.efectuada) if ejec else False,
                monto_real=monto_real,
                diferencia=diferencia,
            ))
    return filas


@router.get("/{cliente_id}/{anio}/{mes}/fondeo", response_model=FondeoMes)
def fondeo_mes(
    cliente_id: int,
    anio: int,
    mes: int = Path(ge=1, le=12),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Resumen de fondeo por cuenta origen: lo que entra (ingreso de la cuenta)
    vs. lo que sale (transferencias agendadas), y el saldo neto del mes."""
    check_acceso_cliente(cliente_id, current_user, db)

    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id, Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        return FondeoMes(
            cuentas=[], total_ingreso=0, total_presupuestado=0, total_real=0,
            saldo_neto_planificado=0, saldo_neto_real=0,
        )

    # Acumular salidas por cuenta origen.
    SIN_CUENTA = -1
    pres_por_cuenta: dict[int, float] = {}
    real_por_cuenta: dict[int, float] = {}
    nombre_por_cuenta: dict[int, str] = {}

    for cat in presupuesto.categorias:
        for rubro in cat.rubros:
            if rubro.oculto:
                continue
            plan = db.query(PlanTransferencia).filter(
                PlanTransferencia.rubro_id == rubro.id, PlanTransferencia.activo.is_(True),
            ).first()
            if plan is None:
                continue
            key = plan.cuenta_origen_id if plan.cuenta_origen_id is not None else SIN_CUENTA
            nombre_por_cuenta.setdefault(
                key, plan.cuenta_origen.nombre if plan.cuenta_origen else "Sin cuenta asignada"
            )

            valor = _valor_mes(rubro, mes)
            presupuestado = float(valor.presupuestado) if valor and valor.presupuestado is not None else 0.0
            pres_por_cuenta[key] = pres_por_cuenta.get(key, 0.0) + presupuestado

            ejec = db.query(EjecucionTransferencia).filter(
                EjecucionTransferencia.plan_id == plan.id,
                EjecucionTransferencia.anio == anio,
                EjecucionTransferencia.mes == mes,
            ).first()
            if ejec and ejec.monto_real is not None:
                real_por_cuenta[key] = real_por_cuenta.get(key, 0.0) + float(ejec.monto_real)

    filas: list[FondeoCuenta] = []
    for key, nombre in sorted(nombre_por_cuenta.items(), key=lambda kv: kv[1]):
        ingreso = 0.0
        if key != SIN_CUENTA:
            cuenta = db.query(CuentaFinanciera).filter(CuentaFinanciera.id == key).first()
            ingreso = float(cuenta.ingreso_mensual) if cuenta and cuenta.ingreso_mensual is not None else 0.0
        pres = round(pres_por_cuenta.get(key, 0.0), 2)
        real = round(real_por_cuenta.get(key, 0.0), 2)
        filas.append(FondeoCuenta(
            cuenta_id=None if key == SIN_CUENTA else key,
            cuenta_nombre=nombre,
            ingreso=round(ingreso, 2),
            total_presupuestado=pres,
            total_real=real,
            saldo_planificado=round(ingreso - pres, 2),
            saldo_real=round(ingreso - real, 2),
        ))

    total_ingreso = round(sum(f.ingreso for f in filas), 2)
    total_pres = round(sum(f.total_presupuestado for f in filas), 2)
    total_real = round(sum(f.total_real for f in filas), 2)
    return FondeoMes(
        cuentas=filas,
        total_ingreso=total_ingreso,
        total_presupuestado=total_pres,
        total_real=total_real,
        saldo_neto_planificado=round(total_ingreso - total_pres, 2),
        saldo_neto_real=round(total_ingreso - total_real, 2),
    )


@router.patch("/{cliente_id}/ejecucion/{plan_id}/{anio}/{mes}", response_model=dict)
def patch_ejecucion(
    cliente_id: int,
    plan_id: int,
    anio: int,
    mes: int = Path(ge=1, le=12),
    body: EjecucionPatch = ...,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Marca efectuada / registra el monto real de un plan en un mes. El monto
    real se refleja en el `ejecutado` del rubro vía un MovimientoPresupuesto."""
    check_acceso_cliente(cliente_id, current_user, db)

    plan = db.query(PlanTransferencia).filter(PlanTransferencia.id == plan_id).first()
    if not plan:
        raise HTTPException(404, "Plan no encontrado")
    if _cliente_id_de_plan(plan) != cliente_id:
        raise HTTPException(403, "El plan no pertenece a este cliente")
    if plan.rubro.categoria.presupuesto.anio != anio:
        raise HTTPException(400, "El año no corresponde al presupuesto del rubro")

    ejec = db.query(EjecucionTransferencia).filter(
        EjecucionTransferencia.plan_id == plan_id,
        EjecucionTransferencia.anio == anio,
        EjecucionTransferencia.mes == mes,
    ).first()
    if ejec is None:
        ejec = EjecucionTransferencia(plan_id=plan_id, anio=anio, mes=mes)
        db.add(ejec)
        db.flush()

    fields = body.model_fields_set
    if "efectuada" in fields and body.efectuada is not None:
        ejec.efectuada = body.efectuada
    if "fecha_efectuada" in fields:
        ejec.fecha_efectuada = body.fecha_efectuada

    rubro_id = plan.rubro_id
    if "monto_real" in fields:
        ejec.monto_real = body.monto_real
        _sincronizar_movimiento(ejec, rubro_id, anio, mes, plan.dia_pago, plan.cuenta_como_gasto, db)
        _recalcular_ejecutado(rubro_id, mes, db)

    db.commit()
    return {
        "ok": True,
        "efectuada": ejec.efectuada,
        "monto_real": float(ejec.monto_real) if ejec.monto_real is not None else None,
    }


def _sincronizar_movimiento(
    ejec: EjecucionTransferencia, rubro_id: int, anio: int, mes: int,
    dia_pago: int | None, cuenta_como_gasto: bool, db: Session,
) -> None:
    """Crea / actualiza / borra el MovimientoPresupuesto que materializa el monto
    real de la ejecución, manteniendo el ejecutado en una sola fuente de verdad.

    Si el ruteo es solo movimiento de dinero (cuenta_como_gasto=False), no se
    crea ningún movimiento: la transferencia se lleva en el checklist y el
    fondeo, pero no cuenta como gasto del presupuesto."""
    mov = None
    if ejec.movimiento_id is not None:
        mov = db.query(MovimientoPresupuesto).filter(
            MovimientoPresupuesto.id == ejec.movimiento_id
        ).first()

    if ejec.monto_real is None or not cuenta_como_gasto:
        # Sin monto real, o es solo movimiento de dinero → sin movimiento espejo.
        if mov is not None:
            db.delete(mov)
        ejec.movimiento_id = None
        return

    fecha = ejec.fecha_efectuada or date(anio, mes, min(dia_pago or 1, 28))
    if mov is None:
        mov = MovimientoPresupuesto(
            rubro_id=rubro_id,
            mes=mes,
            tipo=TipoMovimiento.GASTO,
            monto=float(ejec.monto_real),
            descripcion="Transferencia del mes",
            fecha=fecha,
        )
        db.add(mov)
        db.flush()
        ejec.movimiento_id = mov.id
    else:
        mov.monto = float(ejec.monto_real)
        mov.mes = mes
        mov.fecha = fecha
