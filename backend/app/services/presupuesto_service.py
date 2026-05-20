"""
Lógica de negocio reutilizable para el módulo de presupuesto.
Separada de los routers para poder ser usada en predicción, tests y exports.
"""
from app.models.presupuesto import NombreCategoria, Presupuesto
from app.schemas.presupuesto import ResumenAnual, ResumenMensual

CATEGORIAS_INGRESO: set[NombreCategoria] = {NombreCategoria.INGRESOS}
CATEGORIAS_AHORRO: set[NombreCategoria] = {NombreCategoria.AHORROS_PROVISIONES}


def calcular_resumen_mes(presupuesto: Presupuesto, mes: int) -> ResumenMensual:
    """Calcula totales de ingresos, ahorros y gastos para un mes dado."""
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
    return ResumenMensual(
        mes=mes,
        total_ingresos=total_ingresos,
        total_ahorros=total_ahorros,
        total_gastos=total_gastos,
        saldo=saldo,
        estado=estado,
    )


def calcular_resumen_anual(presupuesto: Presupuesto) -> ResumenAnual:
    """Calcula el resumen de los 12 meses de un presupuesto."""
    meses = [calcular_resumen_mes(presupuesto, mes) for mes in range(1, 13)]
    return ResumenAnual(anio=presupuesto.anio, moneda=presupuesto.moneda, meses=meses)
