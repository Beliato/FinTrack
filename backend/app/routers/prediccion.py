from datetime import datetime, timezone

import numpy as np
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user
from app.models.presupuesto import Presupuesto
from app.models.usuario import Usuario
from app.services.prediccion_service import (
    CATEGORIA_LABELS, construir_historico, predecir, tendencia,
)

router = APIRouter(prefix="/prediccion", tags=["prediccion"])


# ── Schemas ────────────────────────────────────────────────────────────────────

class RubroPrediccion(BaseModel):
    nombre: str
    prediccion: float
    intervalo_inferior: float
    intervalo_superior: float
    confianza: str          # ALTA | MEDIA | BAJA
    n_datos: int
    ultimos_valores: list[float]
    tendencia: str          # ALZA | BAJA | ESTABLE


class CategoriaPrediccion(BaseModel):
    nombre: str
    nombre_display: str
    total_prediccion: float
    rubros: list[RubroPrediccion]


class PrediccionResponse(BaseModel):
    anio_objetivo: int
    mes_objetivo: int
    moneda: str
    generado_en: str
    categorias: list[CategoriaPrediccion]


# ── Endpoint ───────────────────────────────────────────────────────────────────

@router.get("/{cliente_id}", response_model=PrediccionResponse)
def obtener_prediccion(
    cliente_id: int,
    anio: int,
    mes: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_acceso_cliente(cliente_id, current_user, db)

    presupuestos = (
        db.query(Presupuesto)
        .filter(Presupuesto.cliente_id == cliente_id)
        .order_by(Presupuesto.anio)
        .all()
    )
    if not presupuestos:
        raise HTTPException(404, "No hay presupuestos registrados para este cliente")

    moneda = presupuestos[-1].moneda.value

    # Histórico de ejecutado por rubro (solo meses anteriores al objetivo).
    historico = construir_historico(presupuestos, anio, mes)

    # Usar la estructura del presupuesto objetivo (o el más reciente)
    pres_ref = next((p for p in presupuestos if p.anio == anio), presupuestos[-1])

    categorias_out: list[CategoriaPrediccion] = []
    for cat in pres_ref.categorias:
        rubros_out: list[RubroPrediccion] = []
        for rub in cat.rubros:
            serie = historico.get((cat.nombre, rub.nombre), [])
            pred, lower, upper, confianza = predecir(serie)
            arr = np.array(serie, dtype=float) if serie else np.array([0.0])
            rubros_out.append(RubroPrediccion(
                nombre=rub.nombre,
                prediccion=round(pred, 2),
                intervalo_inferior=round(lower, 2),
                intervalo_superior=round(upper, 2),
                confianza=confianza,
                n_datos=len(serie),
                ultimos_valores=[round(v, 2) for v in serie[-6:]],
                tendencia=tendencia(arr),
            ))

        categorias_out.append(CategoriaPrediccion(
            nombre=cat.nombre,
            nombre_display=CATEGORIA_LABELS.get(cat.nombre, cat.nombre),
            total_prediccion=round(sum(r.prediccion for r in rubros_out), 2),
            rubros=rubros_out,
        ))

    return PrediccionResponse(
        anio_objetivo=anio,
        mes_objetivo=mes,
        moneda=moneda,
        generado_en=datetime.now(timezone.utc).isoformat(),
        categorias=categorias_out,
    )
