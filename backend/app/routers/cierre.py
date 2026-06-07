from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user
from app.models.presupuesto import Presupuesto, RubroPresupuesto, ValorMensual
from app.models.usuario import Usuario
from app.services.cierre_service import analizar_cierre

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
    resumen: ResumenCierre
    ajustes: list[AjusteOut]


class AjusteAplicar(BaseModel):
    rubro_id: int
    nuevo_valor: float


class AplicarCierreBody(BaseModel):
    anio_destino: int
    mes_destino: int
    ajustes: list[AjusteAplicar]


# ── Helpers ────────────────────────────────────────────────────────────────────

def _presupuestos_cliente(cliente_id: int, db: Session) -> list[Presupuesto]:
    return (
        db.query(Presupuesto)
        .filter(Presupuesto.cliente_id == cliente_id)
        .order_by(Presupuesto.anio)
        .all()
    )


def _resolver_rubro_destino(
    rubro_origen: RubroPresupuesto, anio_destino: int, presupuestos: list[Presupuesto]
) -> RubroPresupuesto | None:
    """Encuentra el rubro equivalente en el presupuesto del año destino.
    Si el destino es el mismo año, es el mismo rubro. En rollover de diciembre
    a enero, busca por (categoría, nombre) en el presupuesto del nuevo año."""
    if rubro_origen.categoria.presupuesto.anio == anio_destino:
        return rubro_origen
    pres_destino = next((p for p in presupuestos if p.anio == anio_destino), None)
    if pres_destino is None:
        return None
    for cat in pres_destino.categorias:
        if cat.nombre != rubro_origen.categoria.nombre:
            continue
        for rub in cat.rubros:
            if rub.nombre == rubro_origen.nombre:
                return rub
    return None


# ── Endpoints ──────────────────────────────────────────────────────────────────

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
        return analizar_cierre(presupuestos, anio, mes)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/{cliente_id}/aplicar", response_model=dict)
def aplicar_cierre(
    cliente_id: int,
    body: AplicarCierreBody,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)

    if not 1 <= body.mes_destino <= 12:
        raise HTTPException(422, "mes_destino debe estar entre 1 y 12")

    presupuestos = _presupuestos_cliente(cliente_id, db)
    if not presupuestos:
        raise HTTPException(404, "No hay presupuestos registrados para este cliente")

    aplicados = 0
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

        destino = _resolver_rubro_destino(rubro, body.anio_destino, presupuestos)
        if destino is None:
            raise HTTPException(
                404,
                f"No existe presupuesto del año {body.anio_destino} para aplicar el ajuste",
            )

        valor = (
            db.query(ValorMensual)
            .filter(
                ValorMensual.rubro_id == destino.id,
                ValorMensual.mes == body.mes_destino,
            )
            .first()
        )
        if valor is None:
            db.add(ValorMensual(
                rubro_id=destino.id, mes=body.mes_destino, presupuestado=aj.nuevo_valor
            ))
        else:
            valor.presupuestado = aj.nuevo_valor
        aplicados += 1

    db.commit()
    return {"ok": True, "aplicados": aplicados}
