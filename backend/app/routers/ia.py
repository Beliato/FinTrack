"""
Endpoints de IA — wrappean el LLM service con contexto real de la BD.
Todos requieren autenticación. Los de borrador requieren rol ASESOR.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user, require_asesor
from app.models.ahorro import BolsilloAhorro, MovimientoAhorro
from app.models.cierre import CierreMes
from app.models.cliente import Cliente
from app.models.diagnostico import Diagnostico
from app.models.meta import Meta
from app.models.prestamo import Prestamo
from app.models.presupuesto import CategoriaPresupuesto, NombreCategoria, Presupuesto
from app.models.usuario import Usuario
from app.schemas.presupuesto import ResumenMensual
from app.services.cierre_service import analizar_cierre
from app.services.llm_service import (
    generar_analisis_cierre, generar_analisis_narrativo, generar_borrador_recomendacion,
)
from app.services.presupuesto_service import (
    CATEGORIAS_AHORRO, CATEGORIAS_INGRESO, calcular_resumen_anual, calcular_resumen_mes,
)

router = APIRouter(prefix="/ia", tags=["ia"])

MESES_ES = [
    "", "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]

CATEGORIA_LABELS = {
    "INGRESOS": "Ingresos", "AHORROS_PROVISIONES": "Ahorros / Provisiones",
    "VIVIENDA": "Vivienda", "SERVICIOS": "Servicios", "MEDICINA": "Medicina",
    "MOVILIDAD": "Movilidad", "ALIMENTACION": "Alimentación",
    "CREDITOS": "Créditos", "RECREACION": "Recreación", "MASCOTAS": "Mascotas",
    "REGALOS": "Regalos", "OTROS": "Otros", "IMPREVISTOS": "Imprevistos",
}


def _get_nombre_cliente(cliente_id: int, db: Session) -> str:
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        return "Cliente"
    usuario = db.query(Usuario).filter(Usuario.id == cliente.usuario_id).first()
    return usuario.nombre if usuario else "Cliente"


def _contexto_borrador(cliente_id: int, db: Session) -> dict:
    """Construye el contexto completo del cliente para el borrador."""
    nombre = _get_nombre_cliente(cliente_id, db)
    diag = db.query(Diagnostico).filter(Diagnostico.cliente_id == cliente_id).first()

    # Presupuesto del año en curso
    anio = datetime.now().year
    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()

    # Bolsillos con saldo actual
    bolsillos_raw = db.query(BolsilloAhorro).filter(BolsilloAhorro.cliente_id == cliente_id).all()
    bolsillos = []
    for b in bolsillos_raw:
        saldo = db.query(func.sum(MovimientoAhorro.monto)).filter(
            MovimientoAhorro.bolsillo_id == b.id
        ).scalar() or 0
        bolsillos.append({"nombre": b.nombre, "saldo": round(float(saldo), 2), "moneda": b.moneda})

    # Metas
    metas = [
        {
            "nombre": m.nombre,
            "valor_objetivo": float(m.valor_objetivo) if m.valor_objetivo else None,
            "plazo": m.plazo,
            "en_progreso": m.en_progreso,
        }
        for m in db.query(Meta).filter(Meta.cliente_id == cliente_id).all()
    ]

    # Préstamos
    prestamos = [
        {"nombre": p.nombre, "saldo_actual": round(float(p.saldo_actual), 2), "moneda": p.moneda}
        for p in db.query(Prestamo).filter(Prestamo.cliente_id == cliente_id).all()
    ]

    ctx: dict = {
        "cliente_nombre": nombre,
        "bolsillos_ahorro": bolsillos,
        "metas_financieras": metas,
        "prestamos": prestamos,
    }

    if diag:
        ctx["diagnostico"] = {
            "objetivo_asesoria": diag.objetivo_asesoria,
            "sentimiento_financiero": diag.sentimiento,
            "que_cambiar": diag.que_cambiar,
            "metodo_financiero_actual": diag.metodo_financiero,
        }

    if presupuesto:
        resumen = calcular_resumen_anual(presupuesto)
        mes_actual = datetime.now().month
        meses_ejecutados = [m for m in resumen.meses if m.total_ingresos > 0 or m.total_gastos > 0]
        ctx["presupuesto"] = {
            "anio": anio,
            "moneda": presupuesto.moneda,
            "meses_con_deficit": [MESES_ES[m.mes] for m in meses_ejecutados if m.estado == "DEFICIT"],
            "meses_con_superavit": [MESES_ES[m.mes] for m in meses_ejecutados if m.estado == "SUPERAVIT"],
            "mes_actual": MESES_ES[mes_actual],
        }
        # Resumen del mes más reciente con datos
        if meses_ejecutados:
            ultimo = meses_ejecutados[-1]
            ctx["presupuesto"]["ultimo_mes_analizado"] = {
                "mes": MESES_ES[ultimo.mes],
                "ingresos": round(ultimo.total_ingresos, 2),
                "ahorros": round(ultimo.total_ahorros, 2),
                "gastos": round(ultimo.total_gastos, 2),
                "saldo": round(ultimo.saldo, 2),
                "estado": ultimo.estado,
            }

    return ctx


def _contexto_narrativo(presupuesto: Presupuesto, mes: int) -> dict:
    """Construye el contexto detallado de un mes para el análisis narrativo."""
    resumen = calcular_resumen_mes(presupuesto, mes)

    # Desglose por categoría: presupuestado vs ejecutado
    categorias_detalle = []
    for cat in presupuesto.categorias:
        pres_cat = sum(float(v.presupuestado or 0) for r in cat.rubros for v in r.valores if v.mes == mes)
        ejec_cat = sum(float(v.ejecutado or 0) for r in cat.rubros for v in r.valores if v.mes == mes)
        if pres_cat > 0 or ejec_cat > 0:
            diff_pct = round(((ejec_cat - pres_cat) / pres_cat * 100), 1) if pres_cat > 0 else None
            categorias_detalle.append({
                "categoria": CATEGORIA_LABELS.get(cat.nombre.value, cat.nombre.value),
                "presupuestado": round(pres_cat, 2),
                "ejecutado": round(ejec_cat, 2),
                "diferencia_pct": diff_pct,
            })

    # Ordenar por mayor desvío (absoluto)
    categorias_detalle.sort(
        key=lambda c: abs(c["diferencia_pct"] or 0), reverse=True
    )

    return {
        "mes": MESES_ES[mes],
        "anio": presupuesto.anio,
        "moneda": presupuesto.moneda,
        "total_ingresos": round(resumen.total_ingresos, 2),
        "total_ahorros": round(resumen.total_ahorros, 2),
        "total_gastos": round(resumen.total_gastos, 2),
        "saldo": round(resumen.saldo, 2),
        "estado": resumen.estado,
        "categorias": categorias_detalle,
    }


def _mes_anterior(anio: int, mes: int) -> tuple[int, int]:
    if mes <= 1:
        return anio - 1, 12
    return anio, mes - 1


def _racha_cierres(cliente_id: int, anio: int, mes: int, estado: str, db: Session) -> int:
    """Cantidad de meses consecutivos (hacia atrás, incluyendo el actual) cerrados
    con el mismo estado. Usa el historial de cierres registrados."""
    racha = 1
    a, m = _mes_anterior(anio, mes)
    while True:
        cierre = (
            db.query(CierreMes)
            .filter(CierreMes.cliente_id == cliente_id, CierreMes.anio == a, CierreMes.mes == m)
            .first()
        )
        if cierre is None or cierre.estado != estado:
            break
        racha += 1
        a, m = _mes_anterior(a, m)
    return racha


def _contexto_cierre(cliente_id: int, anio: int, mes: int, db: Session) -> dict:
    """Construye el contexto del cierre de mes para la narrativa IA."""
    presupuestos = (
        db.query(Presupuesto)
        .filter(Presupuesto.cliente_id == cliente_id)
        .order_by(Presupuesto.anio)
        .all()
    )
    if not presupuestos:
        raise HTTPException(status_code=404, detail="No hay presupuestos registrados para este cliente")

    try:
        analisis = analizar_cierre(presupuestos, anio, mes)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    resumen = analisis["resumen"]
    sobregirados = sorted(
        (a for a in analisis["ajustes"] if a["sobregiro"]),
        key=lambda a: a["exceso"], reverse=True,
    )[:5]

    ctx: dict = {
        "mes": MESES_ES[mes],
        "anio": anio,
        "moneda": analisis["moneda"],
        "estado": resumen["estado"],
        "monto": resumen["monto"],
        "total_ingresos": resumen["total_ingresos"],
        "total_ahorros": resumen["total_ahorros"],
        "total_gastos": resumen["total_gastos"],
        "rubros_sobregirados": [
            {
                "rubro": a["rubro_nombre"],
                "categoria": a["categoria_display"],
                "presupuestado": a["presupuestado_actual"],
                "ejecutado": a["ejecutado_actual"],
                "exceso": a["exceso"],
            }
            for a in sobregirados
        ],
    }

    racha = _racha_cierres(cliente_id, anio, mes, resumen["estado"], db)
    if racha > 1:
        ctx["racha_meses_mismo_resultado"] = racha

    # Si el mes ya fue cerrado, incluir cuántos ajustes se aplicaron al siguiente.
    cierre = (
        db.query(CierreMes)
        .filter(CierreMes.cliente_id == cliente_id, CierreMes.anio == anio, CierreMes.mes == mes)
        .first()
    )
    if cierre is not None:
        ctx["ajustes_aplicados_mes_siguiente"] = len(cierre.ajustes or [])

    return ctx


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.post("/{cliente_id}/borrador-recomendacion")
def borrador_recomendacion(
    cliente_id: int,
    asesor: Usuario = Depends(require_asesor),
    db: Session = Depends(get_db),
):
    """Genera un borrador de recomendación para el asesor. Solo rol ASESOR."""
    check_acceso_cliente(cliente_id, asesor, db)
    try:
        contexto = _contexto_borrador(cliente_id, db)
        texto = generar_borrador_recomendacion(contexto)
        return {"borrador": texto}
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error al comunicarse con el modelo de IA: {e}")


@router.post("/{cliente_id}/{anio}/{mes}/analisis-narrativo")
def analisis_narrativo(
    cliente_id: int,
    anio: int,
    mes: int = Path(ge=1, le=12),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Genera un análisis narrativo del mes. Accesible para asesor y cliente."""
    check_acceso_cliente(cliente_id, current_user, db)

    presupuesto = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if not presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")

    try:
        contexto = _contexto_narrativo(presupuesto, mes)
        texto = generar_analisis_narrativo(contexto)
        return {"analisis": texto, "mes": mes, "anio": anio}
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error al comunicarse con el modelo de IA: {e}")


@router.post("/{cliente_id}/{anio}/{mes}/analisis-cierre")
def analisis_cierre(
    cliente_id: int,
    anio: int,
    mes: int = Path(ge=1, le=12),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Genera una narrativa IA del cierre de mes (déficit/superávit, rubros
    sobregirados, rachas y ajustes aplicados). Accesible para asesor y cliente."""
    check_acceso_cliente(cliente_id, current_user, db)

    contexto = _contexto_cierre(cliente_id, anio, mes, db)
    try:
        texto = generar_analisis_cierre(contexto)
        return {"analisis": texto, "mes": mes, "anio": anio}
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error al comunicarse con el modelo de IA: {e}")
