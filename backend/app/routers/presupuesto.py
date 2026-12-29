import csv
import io
import math
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user
from app.models.ahorro import BolsilloAhorro, MovimientoAhorro
from app.models.cierre import CierreMes
from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto, NombreCategoria,
    Presupuesto, RubroPresupuesto, TipoCategoria, TipoMovimiento, ValorMensual
)
from app.models.transferencia import PlanTransferencia
from app.models.usuario import Usuario
from app.schemas.presupuesto import (
    CategoriaCreate, CategoriaOut, CategoriaRename, DepositoAhorroCreate, MovimientoCreate, MovimientoOut,
    MovimientosPaginados, MovimientoUpdate, PagoDesdeAhorroCreate, PresupuestoCreate, PresupuestoOut,
    ResumenAnual, ResumenMensual, RubroCreate, RubroOut, RubroVisibilidadUpdate,
    ValorMensualUpdate, ValorPresupuestadoUpdate,
)
from app.models.usuario import ModoMultimoneda, Moneda
from app.services.prediccion_service import construir_historico, predecir
from app.services.presupuesto_service import (
    PLANTILLA_PRESUPUESTO, calcular_resumen_anual, tipo_de_nombre,
)

router = APIRouter(prefix="/presupuesto", tags=["presupuesto"])


# â”€â”€ Helpers de ownership â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def _get_rubro_or_404(rubro_id: int, db: Session) -> RubroPresupuesto:
    rubro = db.query(RubroPresupuesto).filter(RubroPresupuesto.id == rubro_id).first()
    if not rubro:
        raise HTTPException(status_code=404, detail="Rubro no encontrado")
    return rubro


def _get_categoria_or_404(categoria_id: int, db: Session) -> CategoriaPresupuesto:
    cat = db.query(CategoriaPresupuesto).filter(CategoriaPresupuesto.id == categoria_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="CategorÃ­a no encontrada")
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


# â”€â”€ Multimoneda â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def _convertir_a_moneda_presupuesto(monto, moneda_mov, moneda_presupuesto, tipo_cambio) -> float:
    """Convierte el monto de un movimiento a la moneda del presupuesto.

    - `moneda_mov` None o igual a la del presupuesto â†’ factor 1 (movimientos
      histÃ³ricos y de misma moneda quedan idÃ©nticos).
    - `tipo_cambio` estÃ¡ expresado en CRC por USD.
    Nunca corrompe datos: si falta el TC necesario, devuelve el monto sin tocar.
    """
    if monto is None:
        return 0.0
    m = float(monto)
    if moneda_mov is None or moneda_mov == moneda_presupuesto:
        return m
    tc = float(tipo_cambio) if tipo_cambio else 0.0
    if tc <= 0:
        return m
    if moneda_presupuesto == Moneda.CRC and moneda_mov == Moneda.USD:
        return m * tc          # USD â†’ CRC
    if moneda_presupuesto == Moneda.USD and moneda_mov == Moneda.CRC:
        return m / tc          # CRC â†’ USD
    return m


def _recalcular_ejecutado(rubro_id: int, mes: int, db: Session) -> None:
    """Recalcula ValorMensual.ejecutado como la suma de los movimientos del
    rubro/mes, cada uno convertido a la moneda del presupuesto.

    Es self-describing por fila: usa la moneda y el TC propios de cada
    movimiento, nunca una preferencia global â†’ cambiar el modo del usuario
    jamÃ¡s reinterpreta datos ya guardados.
    """
    rubro = db.query(RubroPresupuesto).filter(RubroPresupuesto.id == rubro_id).first()
    if not rubro:
        return
    moneda_presupuesto = rubro.categoria.presupuesto.moneda
    movs = db.query(MovimientoPresupuesto).filter(
        MovimientoPresupuesto.rubro_id == rubro_id,
        MovimientoPresupuesto.mes == mes,
        # Los gastos cubiertos por ahorro no suman al ejecutado: esa plata ya se
        # contabilizÃ³ como ahorro cuando se apartÃ³ (evita doble conteo).
        MovimientoPresupuesto.cubierto_por_ahorro.is_(False),
    ).all()
    total = sum(
        _convertir_a_moneda_presupuesto(m.monto, m.moneda, moneda_presupuesto, m.tipo_cambio)
        for m in movs
    )
    valor = db.query(ValorMensual).filter(
        ValorMensual.rubro_id == rubro_id,
        ValorMensual.mes == mes,
    ).first()
    if valor:
        valor.ejecutado = float(total) if total else None
    elif total:
        db.add(ValorMensual(rubro_id=rubro_id, mes=mes, ejecutado=float(total)))


def _normalizar_moneda(body_moneda, body_tc, monto, moneda_presupuesto, modo):
    """Decide cÃ³mo almacenar (monto, moneda, tipo_cambio) segÃºn el modo del usuario.

    - Misma moneda que el presupuesto â†’ moneda NULL (representaciÃ³n histÃ³rica).
    - CONVERTIR â†’ convierte y almacena ya en la moneda del presupuesto (moneda NULL).
    - ORIGINAL  â†’ conserva monto y moneda originales + tipo de cambio.
    """
    moneda_mov = body_moneda or moneda_presupuesto
    if moneda_mov == moneda_presupuesto:
        return float(monto), None, None
    if not body_tc or body_tc <= 0:
        raise HTTPException(
            status_code=400,
            detail="Se requiere un tipo de cambio para registrar en una moneda distinta a la del presupuesto",
        )
    if modo == ModoMultimoneda.CONVERTIR:
        convertido = _convertir_a_moneda_presupuesto(monto, moneda_mov, moneda_presupuesto, body_tc)
        return float(convertido), None, None
    return float(monto), moneda_mov, float(body_tc)


# â”€â”€ Endpoints â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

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


def _resolver_tipo(nombre: str, tipo_provisto: TipoCategoria | None) -> TipoCategoria:
    """Tipo de una categorÃ­a: el explÃ­cito si viene; si no, el de fÃ¡brica segÃºn
    el nombre; si es un nombre personalizado, GASTO por defecto."""
    if tipo_provisto is not None:
        return tipo_provisto
    try:
        return tipo_de_nombre(NombreCategoria(nombre))
    except ValueError:
        return TipoCategoria.GASTO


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
            tipo=_resolver_tipo(cat_input.nombre, getattr(cat_input, "tipo", None)),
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
    """Crea un presupuesto con categorÃ­as y rubros predefinidos como punto de partida."""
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
            nombre=nombre_cat.value,
            tipo=tipo_de_nombre(nombre_cat),
            orden=orden_cat,
        )
        db.add(cat)
        db.flush()
        for orden_rub, nombre_rub in enumerate(rubros):
            db.add(RubroPresupuesto(categoria_id=cat.id, nombre=nombre_rub, orden=orden_rub))

    db.commit()
    db.refresh(presupuesto)
    return presupuesto


class ClonarPresupuestoBody(BaseModel):
    """Opciones para clonar un presupuesto a otro aÃ±o."""
    # Copiar los montos presupuestados del anio origen como punto de partida.
    copiar_montos: bool = True
    # Proyectar los montos con el modelo de prediccion (basado en el ejecutado
    # historico). Si es True, tiene prioridad sobre copiar_montos.
    usar_prediccion: bool = False


@router.post("/{cliente_id}/{anio_origen}/clonar-a/{anio_destino}", response_model=PresupuestoOut, status_code=201)
def clonar_presupuesto(
    cliente_id: int,
    anio_origen: int,
    anio_destino: int,
    body: ClonarPresupuestoBody = ClonarPresupuestoBody(),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea el presupuesto de `anio_destino` clonando la estructura de `anio_origen`:
    categorÃ­as, rubros (incluyendo su estado oculto) y el ruteo de transferencias
    de cada rubro. Opcionalmente copia los montos presupuestados como base. No
    copia el ejecutado (son datos reales de cada aÃ±o). Permite preparar el aÃ±o
    nuevo sin tener que cerrar diciembre."""
    check_acceso_cliente(cliente_id, current_user, db)

    origen = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio_origen,
    ).first()
    if not origen:
        raise HTTPException(status_code=404, detail=f"No existe un presupuesto para {anio_origen}")

    existente = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio_destino,
    ).first()
    if existente:
        raise HTTPException(status_code=409, detail=f"Ya existe un presupuesto para {anio_destino}")

    nuevo = Presupuesto(cliente_id=cliente_id, anio=anio_destino, moneda=origen.moneda)
    db.add(nuevo)
    db.flush()

    # Si se va a proyectar con el modelo, armamos el historico de ejecutado de
    # TODOS los anios del cliente hasta el anio destino (exclusivo).
    historico = None
    if body.usar_prediccion:
        presupuestos_cliente = db.query(Presupuesto).filter(
            Presupuesto.cliente_id == cliente_id
        ).order_by(Presupuesto.anio).all()
        historico = construir_historico(presupuestos_cliente, anio_destino, 1)

    for cat in origen.categorias:
        nueva_cat = CategoriaPresupuesto(
            presupuesto_id=nuevo.id, nombre=cat.nombre, tipo=cat.tipo, orden=cat.orden
        )
        db.add(nueva_cat)
        db.flush()
        for rub in cat.rubros:
            nuevo_rub = RubroPresupuesto(
                categoria_id=nueva_cat.id, nombre=rub.nombre, orden=rub.orden, oculto=rub.oculto
            )
            db.add(nuevo_rub)
            db.flush()

            if body.usar_prediccion:
                # Proyeccion del modelo (un valor por rubro, segun su historico),
                # aplicada a los 12 meses como punto de partida editable.
                serie = historico.get((cat.nombre, rub.nombre), []) if historico else []
                pred = round(predecir(serie)[0], 2)
                if pred > 0:
                    for mes in range(1, 13):
                        db.add(ValorMensual(rubro_id=nuevo_rub.id, mes=mes, presupuestado=pred))
            elif body.copiar_montos:
                for v in rub.valores:
                    if v.presupuestado is not None:
                        db.add(ValorMensual(
                            rubro_id=nuevo_rub.id, mes=v.mes, presupuestado=v.presupuestado
                        ))

            # Clonar el ruteo de transferencias del rubro (si tiene).
            plan = db.query(PlanTransferencia).filter(
                PlanTransferencia.rubro_id == rub.id
            ).first()
            if plan is not None:
                db.add(PlanTransferencia(
                    rubro_id=nuevo_rub.id,
                    cuenta_origen_id=plan.cuenta_origen_id,
                    cuenta_destino_id=plan.cuenta_destino_id,
                    dia_pago=plan.dia_pago,
                    cuenta_como_gasto=plan.cuenta_como_gasto,
                    activo=plan.activo,
                ))

    db.commit()
    db.refresh(nuevo)
    return nuevo


class RubroOnboarding(BaseModel):
    categoria: NombreCategoria
    nombre: str = Field(min_length=1, max_length=255)
    monto: float = Field(ge=0)


class OnboardingBody(BaseModel):
    """Wizard del primer mes: crea el presupuesto desde la plantilla y carga
    los montos de ingresos y gastos fijos desde el mes de inicio hasta diciembre."""
    moneda: Moneda = Moneda.CRC
    mes_inicio: int = Field(ge=1, le=12)
    ingresos: list[RubroOnboarding]
    gastos_fijos: list[RubroOnboarding]


@router.post("/{cliente_id}/{anio}/onboarding", response_model=PresupuestoOut, status_code=201)
def crear_desde_onboarding(
    cliente_id: int,
    anio: int,
    body: OnboardingBody,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea el primer presupuesto a partir del wizard de onboarding: plantilla
    completa + montos presupuestados de ingresos y gastos fijos, replicados
    de `mes_inicio` a diciembre."""
    check_acceso_cliente(cliente_id, current_user, db)

    existente = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if existente:
        raise HTTPException(status_code=409, detail=f"Ya existe un presupuesto para {anio}")

    presupuesto = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=body.moneda)
    db.add(presupuesto)
    db.flush()

    # Crear la plantilla completa, indexando rubros por (categorÃ­a, nombre).
    rubros_idx: dict[tuple[NombreCategoria, str], RubroPresupuesto] = {}
    categorias_idx: dict[NombreCategoria, CategoriaPresupuesto] = {}
    for orden_cat, (nombre_cat, rubros) in enumerate(PLANTILLA_PRESUPUESTO):
        cat = CategoriaPresupuesto(
            presupuesto_id=presupuesto.id, nombre=nombre_cat.value,
            tipo=tipo_de_nombre(nombre_cat), orden=orden_cat,
        )
        db.add(cat)
        db.flush()
        categorias_idx[nombre_cat] = cat
        for orden_rub, nombre_rub in enumerate(rubros):
            rub = RubroPresupuesto(categoria_id=cat.id, nombre=nombre_rub, orden=orden_rub)
            db.add(rub)
            rubros_idx[(nombre_cat, nombre_rub)] = rub
    db.flush()

    # Cargar montos: rubros de la plantilla se reutilizan; nombres nuevos se
    # crean dentro de su categorÃ­a.
    montos: dict[tuple[NombreCategoria, str], float] = {}
    entradas = [(NombreCategoria.INGRESOS, e) for e in body.ingresos] + [
        (e.categoria, e) for e in body.gastos_fijos
    ]
    for categoria_nombre, entrada in entradas:
        if entrada.monto <= 0:
            continue
        clave = (categoria_nombre, entrada.nombre.strip())
        montos[clave] = montos.get(clave, 0.0) + entrada.monto

    for (categoria_nombre, nombre_rubro), monto in montos.items():
        rubro = rubros_idx.get((categoria_nombre, nombre_rubro))
        if rubro is None:
            cat = categorias_idx[categoria_nombre]
            orden = len([k for k in rubros_idx if k[0] == categoria_nombre])
            rubro = RubroPresupuesto(categoria_id=cat.id, nombre=nombre_rubro, orden=orden)
            db.add(rubro)
            db.flush()
            rubros_idx[(categoria_nombre, nombre_rubro)] = rubro
        for mes in range(body.mes_inicio, 13):
            db.add(ValorMensual(rubro_id=rubro.id, mes=mes, presupuestado=monto))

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


@router.patch("/presupuestado/{rubro_id}/propagar/{desde_mes}", response_model=dict)
def propagar_presupuestado(
    rubro_id: int,
    desde_mes: int = Path(ge=1, le=12),
    body: ValorPresupuestadoUpdate = ...,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aplica el mismo monto presupuestado desde `desde_mes` hasta diciembre
    en un rubro (propagar a la derecha)."""
    rubro = _get_rubro_or_404(rubro_id, db)
    check_acceso_cliente(_cliente_id_de_rubro(rubro), current_user, db)

    existentes = {
        v.mes: v for v in db.query(ValorMensual).filter(
            ValorMensual.rubro_id == rubro_id,
            ValorMensual.mes >= desde_mes,
        ).all()
    }
    for mes in range(desde_mes, 13):
        valor = existentes.get(mes)
        if valor:
            valor.presupuestado = body.presupuestado
        else:
            db.add(ValorMensual(rubro_id=rubro_id, mes=mes, presupuestado=body.presupuestado))
    db.commit()
    return {"ok": True, "desde_mes": desde_mes, "presupuestado": body.presupuestado}


@router.post("/{cliente_id}/{anio}/categoria", response_model=CategoriaOut, status_code=201)
def crear_categoria(
    cliente_id: int,
    anio: int,
    body: CategoriaCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Agrega una categoría personalizada (nombre libre + tipo) a un presupuesto."""
    check_acceso_cliente(cliente_id, current_user, db)
    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id, Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")

    nombre = body.nombre.strip()
    existe = any(c.nombre.lower() == nombre.lower() for c in presupuesto.categorias)
    if existe:
        raise HTTPException(status_code=409, detail=f"Ya existe una categoría '{nombre}'")

    orden = len(presupuesto.categorias)
    cat = CategoriaPresupuesto(
        presupuesto_id=presupuesto.id, nombre=nombre, tipo=body.tipo, orden=orden,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.patch("/categoria/{categoria_id}", response_model=CategoriaOut)
def renombrar_categoria(
    categoria_id: int,
    body: CategoriaRename,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Renombra una categoría (el nombre es libre)."""
    cat = _get_categoria_or_404(categoria_id, db)
    check_acceso_cliente(cat.presupuesto.cliente_id, current_user, db)
    nombre = body.nombre.strip()
    duplicada = any(
        c.id != cat.id and c.nombre.lower() == nombre.lower()
        for c in cat.presupuesto.categorias
    )
    if duplicada:
        raise HTTPException(status_code=409, detail=f"Ya existe una categoría '{nombre}'")
    cat.nombre = nombre
    db.commit()
    db.refresh(cat)
    return cat


@router.delete("/categoria/{categoria_id}", status_code=204)
def eliminar_categoria(
    categoria_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Borra una categoría y, si tiene, sus rubros con todo su histórico
    (valores, movimientos y ruteo de transferencias)."""
    cat = _get_categoria_or_404(categoria_id, db)
    check_acceso_cliente(cat.presupuesto.cliente_id, current_user, db)

    rubro_ids = [r.id for r in cat.rubros]
    if rubro_ids:
        # Borrar primero los movimientos de ahorro espejo (FK sin cascada).
        mov_ids = [
            m.id for m in db.query(MovimientoPresupuesto.id)
            .filter(MovimientoPresupuesto.rubro_id.in_(rubro_ids)).all()
        ]
        if mov_ids:
            db.query(MovimientoAhorro).filter(
                MovimientoAhorro.movimiento_presupuesto_id.in_(mov_ids)
            ).delete(synchronize_session=False)

    db.delete(cat)
    db.commit()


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


@router.patch("/rubro/{rubro_id}", response_model=RubroOut)
def renombrar_rubro(
    rubro_id: int,
    body: RubroCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Renombra un rubro (p.ej. cambiar el nombre de una mascota)."""
    rubro = _get_rubro_or_404(rubro_id, db)
    check_acceso_cliente(_cliente_id_de_rubro(rubro), current_user, db)
    nombre = body.nombre.strip()
    if not nombre:
        raise HTTPException(status_code=422, detail="El nombre no puede estar vacío")
    rubro.nombre = nombre
    db.commit()
    db.refresh(rubro)
    return rubro


@router.patch("/rubro/{rubro_id}/visibilidad", response_model=dict)
def cambiar_visibilidad_rubro(
    rubro_id: int,
    body: RubroVisibilidadUpdate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Oculta o vuelve a mostrar un rubro sin borrarlo (conserva el histÃ³rico)."""
    rubro = _get_rubro_or_404(rubro_id, db)
    check_acceso_cliente(_cliente_id_de_rubro(rubro), current_user, db)
    rubro.oculto = body.oculto
    db.commit()
    return {"ok": True, "oculto": rubro.oculto}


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


# â”€â”€ Movimientos â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

@router.post("/movimiento", response_model=MovimientoOut, status_code=201)
def crear_movimiento(
    body: MovimientoCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rubro = _get_rubro_or_404(body.rubro_id, db)
    check_acceso_cliente(_cliente_id_de_rubro(rubro), current_user, db)

    moneda_presupuesto = rubro.categoria.presupuesto.moneda
    monto, moneda, tipo_cambio = _normalizar_moneda(
        body.moneda, body.tipo_cambio, body.monto, moneda_presupuesto, current_user.modo_multimoneda
    )

    mov = MovimientoPresupuesto(
        rubro_id=body.rubro_id,
        mes=body.mes,
        tipo=body.tipo,
        monto=monto,
        moneda=moneda,
        tipo_cambio=tipo_cambio,
        descripcion=body.descripcion,
        fecha=body.fecha,
        frecuencia_recurrencia=body.frecuencia_recurrencia,
    )
    db.add(mov)
    db.flush()

    _recalcular_ejecutado(body.rubro_id, body.mes, db)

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

    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    moneda_presupuesto = presupuesto.moneda.value if presupuesto else ""

    q = db.query(MovimientoPresupuesto).filter(
        MovimientoPresupuesto.rubro_id.in_(rubro_ids)
    )
    if mes is not None:
        q = q.filter(MovimientoPresupuesto.mes == mes)

    movimientos = q.order_by(MovimientoPresupuesto.fecha.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "fecha", "mes", "tipo", "monto", "moneda", "tipo_cambio", "descripcion", "rubro_id"])
    for m in movimientos:
        moneda_mov = m.moneda.value if m.moneda else moneda_presupuesto
        writer.writerow([m.id, m.fecha, m.mes, m.tipo, m.monto, moneda_mov, m.tipo_cambio or "", m.descripcion or "", m.rubro_id])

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
    # frecuencia_recurrencia acepta null para marcar como no recurrente
    if "frecuencia_recurrencia" in body.model_fields_set or body.frecuencia_recurrencia is not None:
        mov.frecuencia_recurrencia = body.frecuencia_recurrencia
    db.flush()

    # Recalcular ejecutado en los rubros/meses afectados (convirtiendo por fila)
    for rubro_id, mes in {(old_rubro_id, old_mes), (mov.rubro_id, mov.mes)}:
        _recalcular_ejecutado(rubro_id, mes, db)

    db.commit()
    db.refresh(mov)
    return mov


# â”€â”€ Ahorros desde el presupuesto â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def _get_bolsillo_del_cliente(bolsillo_id: int, cliente_id: int, db: Session) -> BolsilloAhorro:
    """Obtiene un bolsillo validando que pertenezca al cliente dado."""
    bolsillo = db.query(BolsilloAhorro).filter(BolsilloAhorro.id == bolsillo_id).first()
    if not bolsillo:
        raise HTTPException(status_code=404, detail="Bolsillo no encontrado")
    if bolsillo.cliente_id != cliente_id:
        raise HTTPException(status_code=403, detail="El bolsillo no pertenece a este cliente")
    return bolsillo


def _monto_en_moneda_bolsillo(monto, moneda_presupuesto, bolsillo, tipo_cambio) -> float:
    """Convierte un monto expresado en la moneda del presupuesto a la del bolsillo.
    Si coinciden, factor 1. Reutiliza el conversor CRC/USD existente."""
    return _convertir_a_moneda_presupuesto(
        monto,
        moneda_mov=moneda_presupuesto,
        moneda_presupuesto=bolsillo.moneda,
        tipo_cambio=tipo_cambio,
    )


@router.post("/deposito-ahorro", response_model=MovimientoOut, status_code=201)
def deposito_ahorro(
    body: DepositoAhorroCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aparta dinero a un bolsillo de ahorro desde el presupuesto.
    Registra el depÃ³sito como movimiento en un rubro de AHORROS (cuenta como
    ahorro y reduce el saldo del mes) y suma al saldo del bolsillo."""
    rubro = _get_rubro_or_404(body.rubro_id, db)
    cliente_id = _cliente_id_de_rubro(rubro)
    check_acceso_cliente(cliente_id, current_user, db)

    if rubro.categoria.tipo != TipoCategoria.AHORRO:
        raise HTTPException(
            status_code=400,
            detail="El depÃ³sito a un ahorro debe registrarse en un rubro de una categorÃ­a de tipo Ahorro",
        )

    bolsillo = _get_bolsillo_del_cliente(body.bolsillo_id, cliente_id, db)
    moneda_presupuesto = rubro.categoria.presupuesto.moneda

    if bolsillo.moneda != moneda_presupuesto and not body.tipo_cambio:
        raise HTTPException(
            status_code=400,
            detail="Se requiere un tipo de cambio porque el bolsillo estÃ¡ en otra moneda",
        )

    mov = MovimientoPresupuesto(
        rubro_id=body.rubro_id,
        mes=body.mes,
        tipo=TipoMovimiento.GASTO,
        monto=float(body.monto),
        descripcion=body.descripcion,
        fecha=body.fecha,
        bolsillo_id=bolsillo.id,
        cubierto_por_ahorro=False,
    )
    db.add(mov)
    db.flush()

    monto_bolsillo = _monto_en_moneda_bolsillo(body.monto, moneda_presupuesto, bolsillo, body.tipo_cambio)
    db.add(MovimientoAhorro(
        bolsillo_id=bolsillo.id,
        fecha=body.fecha,
        monto=float(monto_bolsillo),  # positivo = depÃ³sito
        descripcion=body.descripcion or f"DepÃ³sito desde presupuesto",
        movimiento_presupuesto_id=mov.id,
    ))

    _recalcular_ejecutado(body.rubro_id, body.mes, db)
    db.commit()
    db.refresh(mov)
    return mov


@router.post("/pago-desde-ahorro", response_model=MovimientoOut, status_code=201)
def pago_desde_ahorro(
    body: PagoDesdeAhorroCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cubre un gasto usando dinero de un bolsillo de ahorro.
    El gasto se lista en los movimientos pero NO resta al saldo del mes
    (cubierto_por_ahorro=True); el saldo del bolsillo baja."""
    rubro = _get_rubro_or_404(body.rubro_id, db)
    cliente_id = _cliente_id_de_rubro(rubro)
    check_acceso_cliente(cliente_id, current_user, db)

    bolsillo = _get_bolsillo_del_cliente(body.bolsillo_id, cliente_id, db)
    moneda_presupuesto = rubro.categoria.presupuesto.moneda

    if bolsillo.moneda != moneda_presupuesto and not body.tipo_cambio:
        raise HTTPException(
            status_code=400,
            detail="Se requiere un tipo de cambio porque el bolsillo estÃ¡ en otra moneda",
        )

    mov = MovimientoPresupuesto(
        rubro_id=body.rubro_id,
        mes=body.mes,
        tipo=TipoMovimiento.GASTO,
        monto=float(body.monto),
        descripcion=body.descripcion,
        fecha=body.fecha,
        bolsillo_id=bolsillo.id,
        cubierto_por_ahorro=True,
    )
    db.add(mov)
    db.flush()

    monto_bolsillo = _monto_en_moneda_bolsillo(body.monto, moneda_presupuesto, bolsillo, body.tipo_cambio)
    db.add(MovimientoAhorro(
        bolsillo_id=bolsillo.id,
        fecha=body.fecha,
        monto=-float(monto_bolsillo),  # negativo = retiro
        descripcion=body.descripcion or "Pago desde ahorro",
        movimiento_presupuesto_id=mov.id,
    ))

    _recalcular_ejecutado(body.rubro_id, body.mes, db)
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

    # Si el movimiento estÃ¡ ligado a un bolsillo (depÃ³sito/pago desde ahorro),
    # borrar tambiÃ©n el movimiento de ahorro espejo para mantener ambos ledgers
    # sincronizados.
    if mov.bolsillo_id is not None:
        db.query(MovimientoAhorro).filter(
            MovimientoAhorro.movimiento_presupuesto_id == mov.id
        ).delete(synchronize_session=False)

    db.delete(mov)
    db.flush()

    # Recalcular ejecutado sin este movimiento (convirtiendo por fila)
    _recalcular_ejecutado(rubro_id, mes, db)
    db.commit()


@router.post("/{cliente_id}/{anio}/{mes}/aplicar-recurrentes")
def aplicar_recurrentes(
    cliente_id: int,
    anio: int,
    mes: int = Path(ge=1, le=12),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Copia movimientos recurrentes del mes anterior al mes actual (si no existen ya)."""
    check_acceso_cliente(cliente_id, current_user, db)

    # Determinar mes y aÃ±o de origen
    if mes == 1:
        mes_origen, anio_origen = 12, anio - 1
    else:
        mes_origen, anio_origen = mes - 1, anio

    # Obtener rubro_ids del presupuesto de origen
    presupuesto_origen = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio_origen,
    ).first()
    if not presupuesto_origen:
        return {"creados": 0, "movimientos": []}

    rubro_ids_origen = [r.id for cat in presupuesto_origen.categorias for r in cat.rubros]

    # Movimientos recurrentes del mes anterior (cualquier frecuencia != null)
    movimientos_origen = db.query(MovimientoPresupuesto).filter(
        MovimientoPresupuesto.rubro_id.in_(rubro_ids_origen),
        MovimientoPresupuesto.mes == mes_origen,
        MovimientoPresupuesto.frecuencia_recurrencia.isnot(None),
    ).all()

    if not movimientos_origen:
        return {"creados": 0, "movimientos": []}

    # Rubro_ids vÃ¡lidos para el mes destino (del presupuesto del aÃ±o actual)
    presupuesto_destino = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    rubro_ids_destino = (
        {r.id for cat in presupuesto_destino.categorias for r in cat.rubros}
        if presupuesto_destino else set()
    )

    fecha_destino = date(anio, mes, 1)
    creados = []

    for orig in movimientos_origen:
        # Usar el mismo rubro_id si existe en el presupuesto destino, si no saltar
        rubro_id_destino = orig.rubro_id if orig.rubro_id in rubro_ids_destino else None
        if rubro_id_destino is None:
            continue

        # Verificar duplicado: mismo rubro_id, tipo, descripciÃ³n en mes destino
        existe = db.query(MovimientoPresupuesto).filter(
            MovimientoPresupuesto.rubro_id == rubro_id_destino,
            MovimientoPresupuesto.mes == mes,
            MovimientoPresupuesto.tipo == orig.tipo,
            MovimientoPresupuesto.descripcion == orig.descripcion,
        ).first()
        if existe:
            continue

        nuevo = MovimientoPresupuesto(
            rubro_id=rubro_id_destino,
            mes=mes,
            tipo=orig.tipo,
            monto=orig.monto,
            moneda=orig.moneda,
            tipo_cambio=orig.tipo_cambio,
            descripcion=orig.descripcion,
            fecha=fecha_destino,
            frecuencia_recurrencia=orig.frecuencia_recurrencia,
        )
        db.add(nuevo)
        db.flush()

        # Recalcular ejecutado del rubro/mes destino (convirtiendo por fila)
        _recalcular_ejecutado(rubro_id_destino, mes, db)

        creados.append(nuevo)

    db.commit()
    for m in creados:
        db.refresh(m)

    return {
        "creados": len(creados),
        "movimientos": [MovimientoOut.model_validate(m) for m in creados],
    }


# Solo se alerta sobre categorÃ­as de gasto (no ingresos ni ahorros).
_TIPOS_SIN_ALERTA = {TipoCategoria.INGRESO, TipoCategoria.AHORRO}


@router.get("/{cliente_id}/{anio}/{mes}/alertas")
def alertas_mes(
    cliente_id: int,
    anio: int,
    mes: int = Path(..., ge=1, le=12),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retorna categorÃ­as de gasto que superaron el 80% o 100% del presupuesto en el mes."""
    check_acceso_cliente(cliente_id, current_user, db)
    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        return []

    alertas = []
    for cat in presupuesto.categorias:
        if cat.tipo in _TIPOS_SIN_ALERTA:
            continue
        pres_total = sum(
            float(v.presupuestado or 0)
            for r in cat.rubros for v in r.valores if v.mes == mes
        )
        ejec_total = sum(
            float(v.ejecutado or 0)
            for r in cat.rubros for v in r.valores if v.mes == mes
        )
        if pres_total <= 0:
            continue
        pct = ejec_total / pres_total
        if pct >= 0.8:
            alertas.append({
                "categoria": cat.nombre,
                "presupuestado": round(pres_total, 2),
                "ejecutado": round(ejec_total, 2),
                "porcentaje": round(pct * 100, 1),
                "nivel": "danger" if pct >= 1.0 else "warning",
            })

    return sorted(alertas, key=lambda x: x["porcentaje"], reverse=True)


@router.get("/{cliente_id}/{anio}/tendencia")
def tendencia_anual(
    cliente_id: int,
    anio: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retorna ejecutado y presupuestado por categorÃ­a para los 12 meses."""
    check_acceso_cliente(cliente_id, current_user, db)
    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")

    categorias = []
    for cat in presupuesto.categorias:
        if cat.tipo in _TIPOS_SIN_ALERTA:
            continue
        meses_data = []
        for mes in range(1, 13):
            pres = sum(float(v.presupuestado or 0) for r in cat.rubros for v in r.valores if v.mes == mes)
            ejec = sum(float(v.ejecutado or 0) for r in cat.rubros for v in r.valores if v.mes == mes)
            meses_data.append({"mes": mes, "presupuestado": round(pres, 2), "ejecutado": round(ejec, 2)})
        categorias.append({"nombre": cat.nombre, "meses": meses_data})

    return {"anio": anio, "moneda": presupuesto.moneda, "categorias": categorias}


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


# Definido al final a propósito: la ruta /{cliente_id}/{anio} es un comodín de
# dos segmentos que, si se declarara antes, taparía a /rubro/{id}, /movimiento/{id}
# y demás rutas de dos segmentos. FastAPI resuelve por orden, así que va de último.
@router.delete("/{cliente_id}/{anio}", status_code=204)
def eliminar_presupuesto(
    cliente_id: int,
    anio: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Borra por completo el presupuesto de un año: categorías, rubros, valores,
    movimientos, el ruteo de transferencias de esos rubros y los cierres de ese
    año. Operación destructiva e irreversible."""
    check_acceso_cliente(cliente_id, current_user, db)
    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")

    rubro_ids = [r.id for cat in presupuesto.categorias for r in cat.rubros]
    if rubro_ids:
        # Los movimientos de ahorro espejo no tienen cascada por FK: se borran
        # primero para no violar la restricción al eliminar los movimientos.
        mov_ids = [
            m.id for m in db.query(MovimientoPresupuesto.id)
            .filter(MovimientoPresupuesto.rubro_id.in_(rubro_ids)).all()
        ]
        if mov_ids:
            db.query(MovimientoAhorro).filter(
                MovimientoAhorro.movimiento_presupuesto_id.in_(mov_ids)
            ).delete(synchronize_session=False)

    # Los cierres no cuelgan del presupuesto por FK: se borran aparte.
    db.query(CierreMes).filter(
        CierreMes.cliente_id == cliente_id, CierreMes.anio == anio
    ).delete(synchronize_session=False)

    # El resto (categorías, rubros, valores, movimientos, planes y ejecuciones)
    # cae por cascada ORM/BD al borrar el presupuesto.
    db.delete(presupuesto)
    db.commit()

