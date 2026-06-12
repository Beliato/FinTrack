"""
Lógica del cierre de mes: calcula el resultado del periodo (déficit/superávit),
detecta rubros sobregirados y propone, para cada rubro de gasto, un valor
sugerido para el mes siguiente reutilizando la predicción ([[prediccion_service]]).

No escribe en la base de datos: solo analiza. La aplicación de los ajustes
aceptados por el usuario la hace el router sobre `ValorMensual.presupuestado`.
"""
from app.models.presupuesto import Presupuesto
from app.services.prediccion_service import (
    CATEGORIA_LABELS, construir_historico, predecir,
)
from app.services.presupuesto_service import (
    CATEGORIAS_AHORRO, CATEGORIAS_INGRESO, calcular_resumen_mes,
)


def mes_siguiente(anio: int, mes: int) -> tuple[int, int]:
    """Devuelve (anio, mes) del mes siguiente, rolando diciembre→enero."""
    if mes >= 12:
        return anio + 1, 1
    return anio, mes + 1


def _valor_mes(rubro, mes: int):
    """ValorMensual del rubro para un mes dado, o None."""
    for v in rubro.valores:
        if v.mes == mes:
            return v
    return None


def analizar_cierre(presupuestos: list[Presupuesto], anio: int, mes: int) -> dict:
    """Analiza el cierre del (anio, mes) usando el histórico de todos los
    presupuestos del cliente. Devuelve un dict serializable por el router."""
    pres_actual = next((p for p in presupuestos if p.anio == anio), None)
    if pres_actual is None:
        raise ValueError(f"No hay presupuesto para el año {anio}")

    resumen = calcular_resumen_mes(pres_actual, mes)

    anio_sig, mes_sig = mes_siguiente(anio, mes)
    # Histórico hasta el mes siguiente (incluye el mes que se está cerrando).
    historico = construir_historico(presupuestos, anio_sig, mes_sig)

    ajustes: list[dict] = []
    for cat in pres_actual.categorias:
        if cat.nombre in CATEGORIAS_INGRESO or cat.nombre in CATEGORIAS_AHORRO:
            continue  # solo rubros de gasto
        for rub in cat.rubros:
            valor = _valor_mes(rub, mes)
            presupuestado = float(valor.presupuestado) if valor and valor.presupuestado is not None else 0.0
            ejecutado = float(valor.ejecutado) if valor and valor.ejecutado is not None else 0.0
            sobregiro = ejecutado > presupuestado
            exceso = round(ejecutado - presupuestado, 2) if sobregiro else 0.0

            serie = historico.get((cat.nombre, rub.nombre), [])
            sugerido, _lower, _upper, confianza = predecir(serie)
            sugerido = round(sugerido, 2)

            ajustes.append({
                "rubro_id": rub.id,
                "categoria": cat.nombre.value if hasattr(cat.nombre, "value") else cat.nombre,
                "categoria_display": CATEGORIA_LABELS.get(
                    cat.nombre.value if hasattr(cat.nombre, "value") else cat.nombre,
                    cat.nombre.value if hasattr(cat.nombre, "value") else cat.nombre,
                ),
                "rubro_nombre": rub.nombre,
                "presupuestado_actual": round(presupuestado, 2),
                "ejecutado_actual": round(ejecutado, 2),
                "sobregiro": sobregiro,
                "exceso": exceso,
                "valor_sugerido": sugerido,
                "delta": round(sugerido - presupuestado, 2),
                "confianza": confianza,
                "n_datos": len(serie),
            })

    return {
        "anio": anio,
        "mes": mes,
        "anio_siguiente": anio_sig,
        "mes_siguiente": mes_sig,
        "moneda": pres_actual.moneda.value,
        "resumen": {
            "estado": resumen.estado,
            "saldo": round(resumen.saldo, 2),
            "monto": round(abs(resumen.saldo), 2),
            "total_ingresos": round(resumen.total_ingresos, 2),
            "total_ahorros": round(resumen.total_ahorros, 2),
            "total_gastos": round(resumen.total_gastos, 2),
        },
        "ajustes": ajustes,
    }
