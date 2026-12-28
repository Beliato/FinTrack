from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user
from app.models.cierre import CierreMes
from app.models.presupuesto import (
    CategoriaPresupuesto, Presupuesto, RubroPresupuesto, ValorMensual,
)
from app.models.usuario import Usuario
from app.services.cierre_service import analizar_cierre, mes_siguiente

router = APIRouter(prefix="/cierre", tags=["cierre"])


# ── Schemas ────────────────────────────────────────────────────────────────────

class AjusteOut(BaseModel):
    rubro_id: int
    categoria: str
    categoria_display: str
    rubro_nombre: str
    presupuestado_actual: float
    ejecutado_actual: float
    sobregiro: bool
    exceso: float
    valor_sugerido: float
    delta: float
    confianza: str
    n_datos: int


class ResumenCierre(BaseModel):
    estado: str  # SUPERAVIT | DEFICIT | EQUILIBRIO
    saldo: float
    monto: float
    total_ingresos: float
    total_ahorros: float
    total_gastos: float


class CierreResponse(BaseModel):
    anio: int
    mes: int
    anio_siguiente: int
    mes_siguiente: int
    moneda: str
    # Si el mes ya fue cerrado antes, cuándo (ISO). None = nunca cerrado.
    cerrado_en: str | None
    resumen: ResumenCierre
    ajustes: list[AjusteOut]


class AjusteAplicar(BaseModel):
    rubro_id: int
    nuevo_valor: float


class AplicarCierreBody(BaseModel):
    """Cierra (anio, mes). El destino de los ajustes es siempre el mes
    siguiente, calculado en el servidor."""
    anio: int
    mes: int = Field(ge=1, le=12)
    ajustes: list[AjusteAplicar]


class CierreHistorialOut(BaseModel):
    id: int
    anio: int
    mes: int
    estado: str
    saldo: float
    total_ingresos: float
    total_ahorros: float
    total_gastos: float
    n_ajustes: int
    created_at: str


# ── Helpers ────────────────────────────────────────────────────────────────────

def _presupuestos_cliente(cliente_id: int, db: Session) -> list[Presupuesto]:
    return (
        db.query(Presupuesto)
        .filter(Presupuesto.cliente_id == cliente_id)
        .order_by(Presupuesto.anio)
        .all()
    )


def _clonar_estructura_presupuesto(origen: Presupuesto, anio_destino: int, db: Session) -> Presupuesto:
    """Crea el presupuesto del año destino clonando categorías y rubros del
    origen (sin valores). Permite el rollover de diciembre sin paso manual."""
    nuevo = Presupuesto(cliente_id=origen.cliente_id, anio=anio_destino, moneda=origen.moneda)
    db.add(nuevo)
    db.flush()
    for cat in origen.categorias:
        nueva_cat = CategoriaPresupuesto(
            presupuesto_id=nuevo.id, nombre=cat.nombre, tipo=cat.tipo, orden=cat.orden
        )
        db.add(nueva_cat)
        db.flush()
        for rub in cat.rubros:
            db.add(RubroPresupuesto(
                categoria_id=nueva_cat.id, nombre=rub.nombre, orden=rub.orden
            ))
    db.flush()
    return nuevo


def _rubro_en_presupuesto(
    rubro_origen: RubroPresupuesto, presupuesto: Presupuesto
) -> RubroPresupuesto | None:
    """Rubro equivalente por (categoría, nombre) en otro presupuesto."""
    for cat in presupuesto.categorias:
        if cat.nombre != rubro_origen.categoria.nombre:
            continue
        for rub in cat.rubros:
            if rub.nombre == rubro_origen.nombre:
                return rub
    return None


def _cierre_existente(cliente_id: int, anio: int, mes: int, db: Session) -> CierreMes | None:
    return (
        db.query(CierreMes)
        .filter(CierreMes.cliente_id == cliente_id, CierreMes.anio == anio, CierreMes.mes == mes)
        .first()
    )


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.get("/{cliente_id}/historial", response_model=list[CierreHistorialOut])
def historial_cierres(
    cliente_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)
    cierres = (
        db.query(CierreMes)
        .filter(CierreMes.cliente_id == cliente_id)
        .order_by(CierreMes.anio.desc(), CierreMes.mes.desc())
        .all()
    )
    return [
        CierreHistorialOut(
            id=c.id,
            anio=c.anio,
            mes=c.mes,
            estado=c.estado,
            saldo=float(c.saldo),
            total_ingresos=float(c.total_ingresos),
            total_ahorros=float(c.total_ahorros),
            total_gastos=float(c.total_gastos),
            n_ajustes=len(c.ajustes or []),
            created_at=c.created_at.isoformat(),
        )
        for c in cierres
    ]


@router.get("/{cliente_id}", response_model=CierreResponse)
def obtener_cierre(
    cliente_id: int,
    anio: int = Query(...),
    mes: int = Query(..., ge=1, le=12),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)

    presupuestos = _presupuestos_cliente(cliente_id, db)
    if not presupuestos:
        raise HTTPException(404, "No hay presupuestos registrados para este cliente")

    try:
        analisis = analizar_cierre(presupuestos, anio, mes)
    except ValueError as e:
        raise HTTPException(404, str(e))

    previo = _cierre_existente(cliente_id, anio, mes, db)
    analisis["cerrado_en"] = previo.created_at.isoformat() if previo else None
    return analisis


@router.post("/{cliente_id}/aplicar", response_model=dict)
def aplicar_cierre(
    cliente_id: int,
    body: AplicarCierreBody,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)

    presupuestos = _presupuestos_cliente(cliente_id, db)
    if not presupuestos:
        raise HTTPException(404, "No hay presupuestos registrados para este cliente")

    # Resumen del mes que se cierra (snapshot para el historial).
    try:
        analisis = analizar_cierre(presupuestos, body.anio, body.mes)
    except ValueError as e:
        raise HTTPException(404, str(e))

    anio_destino, mes_destino = mes_siguiente(body.anio, body.mes)
    pres_destino = next((p for p in presupuestos if p.anio == anio_destino), None)
    presupuesto_creado = False

    aplicados: list[dict] = []
    for aj in body.ajustes:
        rubro = (
            db.query(RubroPresupuesto)
            .filter(RubroPresupuesto.id == aj.rubro_id)
            .first()
        )
        if rubro is None:
            continue
        # Verificar que el rubro pertenece al cliente (anti-IDOR).
        if rubro.categoria.presupuesto.cliente_id != cliente_id:
            raise HTTPException(403, "Un rubro no pertenece a este cliente")

        # Resolver el rubro destino; en rollover de año, clonar la estructura
        # del presupuesto si el año siguiente aún no existe.
        if rubro.categoria.presupuesto.anio == anio_destino:
            destino = rubro
        else:
            if pres_destino is None:
                pres_destino = _clonar_estructura_presupuesto(
                    rubro.categoria.presupuesto, anio_destino, db
                )
                presupuesto_creado = True
            destino = _rubro_en_presupuesto(rubro, pres_destino)
            if destino is None:
                # Rubro creado después del clon (o estructura divergente).
                continue

        valor = (
            db.query(ValorMensual)
            .filter(
                ValorMensual.rubro_id == destino.id,
                ValorMensual.mes == mes_destino,
            )
            .first()
        )
        valor_anterior = float(valor.presupuestado) if valor and valor.presupuestado is not None else None
        if valor is None:
            db.add(ValorMensual(
                rubro_id=destino.id, mes=mes_destino, presupuestado=aj.nuevo_valor
            ))
        else:
            valor.presupuestado = aj.nuevo_valor

        aplicados.append({
            "rubro_id": rubro.id,
            "rubro_nombre": rubro.nombre,
            "categoria": analisis_categoria_de(analisis, rubro.id),
            "valor_anterior": valor_anterior,
            "nuevo_valor": aj.nuevo_valor,
        })

    # Registrar (o reemplazar) el cierre en el historial.
    resumen = analisis["resumen"]
    cierre = _cierre_existente(cliente_id, body.anio, body.mes, db)
    if cierre is None:
        cierre = CierreMes(cliente_id=cliente_id, anio=body.anio, mes=body.mes)
        db.add(cierre)
    cierre.estado = resumen["estado"]
    cierre.saldo = resumen["saldo"]
    cierre.total_ingresos = resumen["total_ingresos"]
    cierre.total_ahorros = resumen["total_ahorros"]
    cierre.total_gastos = resumen["total_gastos"]
    cierre.ajustes = aplicados
    cierre.created_at = datetime.now(timezone.utc)

    db.commit()
    return {
        "ok": True,
        "aplicados": len(aplicados),
        "anio_destino": anio_destino,
        "mes_destino": mes_destino,
        "presupuesto_creado": presupuesto_creado,
        "estado": resumen["estado"],
        "saldo": resumen["saldo"],
    }


def analisis_categoria_de(analisis: dict, rubro_id: int) -> str | None:
    for aj in analisis["ajustes"]:
        if aj["rubro_id"] == rubro_id:
            return aj["categoria"]
    return None
