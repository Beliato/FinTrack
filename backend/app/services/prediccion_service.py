"""
Lógica pura de predicción reutilizable por el router de predicción y por el
cierre de mes. Mantiene un único algoritmo de proyección para que ambos den
exactamente el mismo valor sugerido por rubro.
"""
import numpy as np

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


def _weighted_avg(arr: np.ndarray) -> float:
    n = len(arr)
    w = np.array([0.65 ** (n - i - 1) for i in range(n)], dtype=float)
    w /= w.sum()
    return float(np.dot(w, arr))


def tendencia(arr: np.ndarray) -> str:
    if len(arr) < 2:
        return "ESTABLE"
    slope = float(np.polyfit(range(len(arr)), arr, 1)[0])
    umbral = float(np.mean(arr)) * 0.05
    if slope > umbral:
        return "ALZA"
    if slope < -umbral:
        return "BAJA"
    return "ESTABLE"


def predecir(serie: list[float]) -> tuple[float, float, float, str]:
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


def construir_historico(presupuestos: list, anio: int, mes: int) -> dict[tuple, list[float]]:
    """Histórico cronológico de ejecutado por rubro, solo meses anteriores
    a (anio, mes). Key = (cat.nombre, rub.nombre)."""
    historico: dict[tuple, list[float]] = {}
    for pres in presupuestos:
        for cat in pres.categorias:
            for rub in cat.rubros:
                key = (cat.nombre, rub.nombre)
                if key not in historico:
                    historico[key] = []
                for val in sorted(rub.valores, key=lambda v: v.mes):
                    if (pres.anio, val.mes) < (anio, mes) and val.ejecutado is not None:
                        historico[key].append(float(val.ejecutado))
    return historico
