"""
Lógica de negocio reutilizable para el módulo de presupuesto.
Separada de los routers para poder ser usada en predicción, tests y exports.
"""
from app.models.presupuesto import NombreCategoria, Presupuesto, TipoCategoria
from app.schemas.presupuesto import ResumenAnual, ResumenMensual

# Compat: algunos módulos aún importan estos sets. La clasificación real hoy la
# da CategoriaPresupuesto.tipo (ver tipo_de_nombre para las de fábrica).
CATEGORIAS_INGRESO: set[NombreCategoria] = {NombreCategoria.INGRESOS}
CATEGORIAS_AHORRO: set[NombreCategoria] = {NombreCategoria.AHORROS_PROVISIONES}


def tipo_de_nombre(nombre: NombreCategoria) -> TipoCategoria:
    """Tipo por defecto de una categoría de fábrica, según su nombre."""
    if nombre == NombreCategoria.INGRESOS:
        return TipoCategoria.INGRESO
    if nombre == NombreCategoria.AHORROS_PROVISIONES:
        return TipoCategoria.AHORRO
    return TipoCategoria.GASTO

# Plantilla genérica: lista ordenada de (NombreCategoria, [rubros])
# Refleja un hogar costarricense típico y sirve como punto de partida.
PLANTILLA_PRESUPUESTO: list[tuple[NombreCategoria, list[str]]] = [
    (NombreCategoria.INGRESOS, [
        "Salario principal",
        "Salario secundario",
        "Otros ingresos",
    ]),
    (NombreCategoria.AHORROS_PROVISIONES, [
        "Fondo de emergencia",
        "Ahorro programado",
        "Pensión voluntaria",
        "Aguinaldo / bonos",
    ]),
    (NombreCategoria.VIVIENDA, [
        "Alquiler / hipoteca",
        "Mantenimiento del hogar",
        "Cuota condominial",
    ]),
    (NombreCategoria.SERVICIOS, [
        "Electricidad",
        "Agua",
        "Internet",
        "Teléfono / celular",
        "Plataformas digitales",
    ]),
    (NombreCategoria.MEDICINA, [
        "CCSS",
        "Seguro médico privado",
        "Medicamentos",
        "Consultas y exámenes",
    ]),
    (NombreCategoria.MOVILIDAD, [
        "Combustible",
        "Marchamo y seguro del carro",
        "Mantenimiento vehículo",
        "Transporte público / Uber",
    ]),
    (NombreCategoria.ALIMENTACION, [
        "Supermercado",
        "Comidas fuera de casa",
        "Sodas y cafeterías",
    ]),
    (NombreCategoria.CREDITOS, [
        "Tarjeta de crédito",
        "Préstamo personal",
        "Préstamo vehículo",
    ]),
    (NombreCategoria.RECREACION, [
        "Entretenimiento",
        "Viajes y vacaciones",
        "Deporte y hobbies",
    ]),
    (NombreCategoria.MASCOTAS, [
        "Alimentación mascotas",
        "Veterinario",
    ]),
    (NombreCategoria.REGALOS, [
        "Regalos y celebraciones",
        "Donaciones",
    ]),
    (NombreCategoria.OTROS, [
        "Ropa y calzado",
        "Educación y cursos",
        "Gastos personales",
        "Peluquería / estética",
    ]),
    (NombreCategoria.IMPREVISTOS, [
        "Imprevistos",
    ]),
]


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
        if cat.tipo == TipoCategoria.INGRESO:
            total_ingresos += total_cat
        elif cat.tipo == TipoCategoria.AHORRO:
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
