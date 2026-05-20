from datetime import datetime, timezone

import numpy as np
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.cliente import Cliente
from app.models.presupuesto import Presupuesto
from app.models.usuario import Rol, Usuario

router = APIRouter(prefix="/prediccion", tags=["prediccion"])

CATEGORIA_LABELS: dict[str, str] = {
    "INGRESOS": "Ingresos",
    "AHORROS_PROVISIONES": "Ahorros / Provisiones",
    "VIVIENDA": "Vivienda",
    "SERVICIOS": "Servicios",
    "MEDICINA": "Medicina",
    "MOVILIDAD": "Movilidad",
    "ALIMENTACION": "Alimentación y Hogar",
    "CREDITOS": "Créditos",
    "RECREACION": "Recreación",
    "MASCOTAS": "Mascotas",
    "REGALOS": "Regalos",
    "OTROS": "Otros",
    "IMPREVISTOS": "Imprevistos",
}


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


# ── Algoritmo ──────────────────────────────────────────────────────────────────

def _weighted_avg(arr: np.ndarray) -> float:
    n = len(arr)
    w = np.array([0.65 ** (n - i - 1) for i in range(n)], dtype=float)
    w /= w.sum()
    return float(np.dot(w, arr))


def _tendencia(arr: np.ndarray) -> str:
    if len(arr) < 2:
        return "ESTABLE"
    slope = float(np.polyfit(range(len(arr)), arr, 1)[0])
    umbral = float(np.mean(arr)) * 0.05
    if slope > umbral:
        return "ALZA"
    if slope < -umbral:
        return "BAJA"
    return "ESTABLE"


def _predecir(serie: list[float]) -> tuple[float, float, float, str]:
    """Devuelve (prediccion, inferior, superior, confianza)."""
    if not serie:
        return 0.0, 0.0, 0.0, "BAJA"

    arr = np.array(serie, dtype=float)
    n = len(arr)

    if n < 4:
        pred = _weighted_avg(arr)
        std = float(np.std(arr)) if n > 1 else pred * 0.30
        confianza = "BAJA"
    elif n < 8:
        pred = _weighted_avg(arr)
        std = float(np.std(arr))
        confianza = "MEDIA"
    else:
        try:
            from statsmodels.tsa.holtwinters import ExponentialSmoothing
            model = ExponentialSmoothing(
                arr,
                trend="add",
                seasonal=None,
                initialization_method="estimated",
            )
            fit = model.fit(optimized=True, remove_bias=True)
            fc = fit.forecast(1)
            pred = float(fc.iloc[0]) if hasattr(fc, "iloc") else float(fc[0])
            std = float(np.std(fit.resid))
            confianza = "ALTA" if n >= 12 else "MEDIA"
        except Exception:
            pred = _weighted_avg(arr)
            std = float(np.std(arr))
            confianza = "MEDIA"

    pred = max(0.0, pred)
    return pred, max(0.0, pred - 1.96 * std), pred + 1.96 * std, confianza


# ── Endpoint ───────────────────────────────────────────────────────────────────

@router.get("/{cliente_id}", response_model=PrediccionResponse)
def obtener_prediccion(
    cliente_id: int,
    anio: int,
    mes: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(404, "Cliente no encontrado")
    if current_user.rol == Rol.CLIENTE and cliente.usuario_id != current_user.id:
        raise HTTPException(403, "Acceso denegado")

    presupuestos = (
        db.query(Presupuesto)
        .filter(Presupuesto.cliente_id == cliente_id)
        .order_by(Presupuesto.anio)
        .all()
    )
    if not presupuestos:
        raise HTTPException(404, "No hay presupuestos registrados para este cliente")

    moneda = presupuestos[-1].moneda.value

    # Construir histórico: {(cat_nombre, rub_nombre): [ejecutado en orden cronológico]}
    historico: dict[tuple, list[float]] = {}
    for pres in presupuestos:
        for cat in pres.categorias:
            for rub in cat.rubros:
                key = (cat.nombre, rub.nombre)
                if key not in historico:
                    historico[key] = []
                for val in sorted(rub.valores, key=lambda v: v.mes):
                    # Solo datos anteriores al mes objetivo
                    if (pres.anio, val.mes) < (anio, mes) and val.ejecutado is not None:
                        historico[key].append(float(val.ejecutado))

    # Usar la estructura del presupuesto objetivo (o el más reciente)
    pres_ref = next((p for p in presupuestos if p.anio == anio), presupuestos[-1])

    categorias_out: list[CategoriaPrediccion] = []
    for cat in pres_ref.categorias:
        rubros_out: list[RubroPrediccion] = []
        for rub in cat.rubros:
            serie = historico.get((cat.nombre, rub.nombre), [])
            pred, lower, upper, confianza = _predecir(serie)
            arr = np.array(serie, dtype=float) if serie else np.array([0.0])
            rubros_out.append(RubroPrediccion(
                nombre=rub.nombre,
                prediccion=round(pred, 2),
                intervalo_inferior=round(lower, 2),
                intervalo_superior=round(upper, 2),
                confianza=confianza,
                n_datos=len(serie),
                ultimos_valores=[round(v, 2) for v in serie[-6:]],
                tendencia=_tendencia(arr),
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
