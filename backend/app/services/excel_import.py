"""
Parser del Excel de Carolina para importar datos a la BD.
Soporta hojas: Diagnóstico, Recomendaciones, PRESUPUESTO 2025, PRESUPUESTO 2026,
               Ahorros, MIS METAS, prestamos.
"""
from datetime import date, datetime

import openpyxl
from sqlalchemy.orm import Session

from app.models.ahorro import BolsilloAhorro, MovimientoAhorro
from app.models.diagnostico import Diagnostico, Recomendacion
from app.models.meta import Meta, Plazo
from app.models.presupuesto import (
    CategoriaPresupuesto, NombreCategoria, Presupuesto, RubroPresupuesto, TipoCategoria, ValorMensual
)
from app.models.prestamo import Prestamo
from app.models.usuario import Moneda

# Mapeo de texto de la hoja → enum NombreCategoria
CATEGORIA_MAP: dict[str, NombreCategoria] = {
    "INGRESOS": NombreCategoria.INGRESOS,
    "AHORROS/PROVISIONES": NombreCategoria.AHORROS_PROVISIONES,
    "VIVIENDA": NombreCategoria.VIVIENDA,
    "SERVICIOS": NombreCategoria.SERVICIOS,
    "MEDICINA": NombreCategoria.MEDICINA,
    "MOVILIDAD": NombreCategoria.MOVILIDAD,
    "ALIMENTACION Y HOGAR": NombreCategoria.ALIMENTACION,
    "ALIMENTACIÓN Y HOGAR": NombreCategoria.ALIMENTACION,
    "CRÉDITOS": NombreCategoria.CREDITOS,
    "CREDITOS": NombreCategoria.CREDITOS,
    "RECREACIÓN": NombreCategoria.RECREACION,
    "RECREACION": NombreCategoria.RECREACION,
    "MASCOTAS": NombreCategoria.MASCOTAS,
    "REGALOS": NombreCategoria.REGALOS,
    "OTROS": NombreCategoria.OTROS,
    "IMPREVISTOS": NombreCategoria.IMPREVISTOS,
}


def _tipo_categoria(nombre: NombreCategoria) -> TipoCategoria:
    if nombre == NombreCategoria.INGRESOS:
        return TipoCategoria.INGRESO
    if nombre == NombreCategoria.AHORROS_PROVISIONES:
        return TipoCategoria.AHORRO
    return TipoCategoria.GASTO


# Filas de totales que deben ignorarse al crear rubros
FILAS_TOTALES = {
    "TOTAL INGRESOS", "TOTAL AHORROS/PROVISIONES", "TOTAL VIVIENDA", "TOTAL SERVICIOS",
    "TOTAL MEDICINA", "TOTAL MOVILIDAD", "TOTAL ALIMENTACIÓN Y HOGAR",
    "TOTAL ALIMENTACION Y HOGAR", "TOTAL CRÉDITOS", "TOTAL CREDITOS",
    "TOTAL RECREACIÓN", "TOTAL RECREACION", "TOTAL MASCOTAS", "TOTAL REGALOS",
    "TOTAL OTROS", "TOTAL GASTOS", "INGRESOS - AHORRO - GASTOS", "ESTADO DEL PRESUPUESTO",
}


def _safe_float(v) -> float | None:
    if v is None or v == "" or str(v).strip() in ("#REF!", "#DIV/0!", "#VALUE!", "#N/A", "#NAME?"):
        return None
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


def _safe_str(v) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s if s else None


def importar_diagnostico(db: Session, cliente_id: int, ws) -> dict:
    data: dict[str, str | None] = {}
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True):
        key = _safe_str(row[0])
        val = _safe_str(row[1]) if len(row) > 1 else None
        if not key:
            continue
        data[key] = val

    diag = db.query(Diagnostico).filter(Diagnostico.cliente_id == cliente_id).first()
    campos = {
        "metodo_financiero": data.get("¿Tienen algún metodo financiero para organizarce? "),
        "sentimiento": data.get("¿Cómo te sientes respecto al manejo de tu dinero?"),
        "ingresos_fijos": data.get("¿Tienes ingresos fijos?"),
        "conoce_finanzas": data.get("¿Conoces tus finanzas? ¿Cuánto dinero recibiste el último año? "),
        "hace_presupuesto": data.get("¿Realizas presupuesto, Cómo lo realizas?"),
        "revisa_finanzas": data.get("¿Revisas tus finanzas? ¿Cada Cuanto? ¿Anual, Mensual, semanal?"),
        "tiene_emprendimiento": data.get("Tienes emprendimiento"),
        "cuentas_separadas": data.get("¿Tus cuentas estan separadas?"),
        "objetivo_asesoria": data.get("¿cuál es tu principal objetivo con esta asesoria?"),
        "que_cambiar": data.get("¿Reconoces algo que debas cambiar para mejorar tus finanzas?"),
        "referido_por": data.get("¿Por donde me conociste?"),
        "es_padre_madre": data.get("Eres Mamá/papá "),
        "num_hijos": data.get("No Hijos"),
        "responsable_finanzas": data.get("¿Eres tu el responsable de las finanzas en tu hogar?"),
    }
    if diag:
        for k, v in campos.items():
            setattr(diag, k, v)
    else:
        diag = Diagnostico(cliente_id=cliente_id, **campos)
        db.add(diag)
    db.flush()
    return {"diagnostico": "importado"}


def importar_recomendaciones(db: Session, cliente_id: int, asesor_id: int, ws) -> dict:
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, values_only=True):
        texto = _safe_str(row[0])
        if texto and len(texto) > 10:
            existing = db.query(Recomendacion).filter(
                Recomendacion.cliente_id == cliente_id,
                Recomendacion.contenido == texto,
            ).first()
            if not existing:
                db.add(Recomendacion(cliente_id=cliente_id, asesor_id=asesor_id, contenido=texto))
    db.flush()
    return {"recomendaciones": "importadas"}


def importar_presupuesto(db: Session, cliente_id: int, ws, anio: int) -> dict:
    """
    Estructura del Excel 2026:
    Col B: CATEGORÍA / nombre categoría
    Col C: RUBRO / nombre rubro
    Cols D,E,F,G,H,I,J,K,L,M,N,O: pares (presupuestado, ejecutado) para ene-jun
    Cols P,Q,R,S,T,U: solo presupuestado jul-dic

    Para 2025 la estructura es ligeramente diferente (sin columna ejecutado en algunos meses).
    Detectamos dinámicamente leyendo el encabezado.
    """
    # Eliminar presupuesto existente
    existing = db.query(Presupuesto).filter(
        Presupuesto.cliente_id == cliente_id,
        Presupuesto.anio == anio,
    ).first()
    if existing:
        db.delete(existing)
        db.flush()

    presupuesto = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(presupuesto)
    db.flush()

    # Leer encabezado (fila 2) para detectar meses y si tienen ejecución
    rows = list(ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True))
    if len(rows) < 2:
        return {"presupuesto": f"{anio} - sin datos"}

    header = rows[1]  # fila de encabezados (CATEGORÍA, RUBRO, ENERO, EJECUCIÓN, ...)
    # Mapeo: col_index → (mes, es_ejecucion)
    MESES = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO",
             "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]
    col_mes_map: dict[int, tuple[int, bool]] = {}
    mes_contador: dict[int, int] = {}  # mes → cuántas veces aparece (presupuestado, ejecutado)

    for col_idx, cell_val in enumerate(header):
        val = _safe_str(cell_val)
        if not val:
            continue
        val_upper = val.upper().strip()
        if val_upper == "EJECUCIÓN" or val_upper == "EJECUCION":
            # Busca el mes anterior sin ejecutado
            for prev_col in range(col_idx - 1, -1, -1):
                if prev_col in col_mes_map and not col_mes_map[prev_col][1]:
                    mes_num = col_mes_map[prev_col][0]
                    col_mes_map[col_idx] = (mes_num, True)
                    break
        elif val_upper in MESES:
            mes_num = MESES.index(val_upper) + 1
            col_mes_map[col_idx] = (mes_num, False)

    # Si no detectamos meses via encabezado, usamos posiciones fijas para 2026
    if not col_mes_map:
        # Fallback: columnas D(3)-U(20) con patrón alternado
        for i, mes in enumerate(range(1, 7)):
            col_mes_map[3 + i * 2] = (mes, False)
            col_mes_map[4 + i * 2] = (mes, True)
        for i, mes in enumerate(range(7, 13)):
            col_mes_map[15 + i] = (mes, False)

    cat_actual: CategoriaPresupuesto | None = None
    cat_orden = 0
    rub_orden = 0

    for row in rows[2:]:
        col_b = _safe_str(row[1]) if len(row) > 1 else None
        col_c = _safe_str(row[2]) if len(row) > 2 else None

        if not col_b and not col_c:
            continue

        # Detectar si es una categoría
        cat_nombre_raw = (col_b or "").upper().strip()
        # Limpiar prefijos TOTAL, ESTADO, etc.
        if cat_nombre_raw.startswith("TOTAL ") or cat_nombre_raw in FILAS_TOTALES:
            continue
        if cat_nombre_raw in FILAS_TOTALES:
            continue

        if cat_nombre_raw in CATEGORIA_MAP and col_c is None:
            # Es una línea de categoría pura
            cat_actual = CategoriaPresupuesto(
                presupuesto_id=presupuesto.id,
                nombre=CATEGORIA_MAP[cat_nombre_raw].value,
                tipo=_tipo_categoria(CATEGORIA_MAP[cat_nombre_raw]),
                orden=cat_orden,
            )
            db.add(cat_actual)
            db.flush()
            cat_orden += 1
            rub_orden = 0
            continue

        # Línea con categoría en B y rubro en C (primera fila de la categoría)
        if col_b and col_c and cat_nombre_raw in CATEGORIA_MAP:
            cat_actual = CategoriaPresupuesto(
                presupuesto_id=presupuesto.id,
                nombre=CATEGORIA_MAP[cat_nombre_raw].value,
                tipo=_tipo_categoria(CATEGORIA_MAP[cat_nombre_raw]),
                orden=cat_orden,
            )
            db.add(cat_actual)
            db.flush()
            cat_orden += 1
            rub_orden = 0

        # Crear rubro
        nombre_rubro = col_c or col_b
        if not nombre_rubro or not cat_actual:
            continue
        nombre_rubro = nombre_rubro.strip().replace("\n", " ")

        if nombre_rubro.upper() in FILAS_TOTALES:
            continue

        rubro = RubroPresupuesto(
            categoria_id=cat_actual.id,
            nombre=nombre_rubro,
            orden=rub_orden,
        )
        db.add(rubro)
        db.flush()
        rub_orden += 1

        # Cargar valores mensuales — usar dict para evitar doble INSERT con autoflush=False
        vm_por_mes: dict[int, ValorMensual] = {}
        for col_idx, (mes_num, es_ejecucion) in col_mes_map.items():
            if col_idx >= len(row):
                continue
            valor = _safe_float(row[col_idx])
            if valor is None:
                continue

            if mes_num not in vm_por_mes:
                vm = ValorMensual(rubro_id=rubro.id, mes=mes_num)
                db.add(vm)
                vm_por_mes[mes_num] = vm
            else:
                vm = vm_por_mes[mes_num]
            if es_ejecucion:
                vm.ejecutado = valor
            else:
                vm.presupuestado = valor

    db.flush()
    return {"presupuesto": f"{anio} importado"}


def importar_ahorros(db: Session, cliente_id: int, ws) -> dict:
    bolsillos: dict[str, BolsilloAhorro] = {}

    # Pre-cargar bolsillos existentes
    existentes = db.query(BolsilloAhorro).filter(BolsilloAhorro.cliente_id == cliente_id).all()
    for b in existentes:
        bolsillos[b.nombre.strip().lower()] = b

    movs_creados = 0
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, values_only=True):
        fecha_raw = row[0] if len(row) > 0 else None
        nombre_bolsillo = _safe_str(row[1]) if len(row) > 1 else None
        monto_raw = row[2] if len(row) > 2 else None

        if not nombre_bolsillo:
            continue
        monto = _safe_float(monto_raw)
        if monto is None:
            continue

        # Parsear fecha
        if isinstance(fecha_raw, datetime):
            fecha = fecha_raw.date()
        elif isinstance(fecha_raw, date):
            fecha = fecha_raw
        else:
            continue

        clave = nombre_bolsillo.strip().lower()
        if clave not in bolsillos:
            bolsillo = BolsilloAhorro(cliente_id=cliente_id, nombre=nombre_bolsillo.strip(), moneda=Moneda.CRC)
            db.add(bolsillo)
            db.flush()
            bolsillos[clave] = bolsillo

        db.add(MovimientoAhorro(
            bolsillo_id=bolsillos[clave].id,
            fecha=fecha,
            monto=monto,
            descripcion=None,
        ))
        movs_creados += 1

    db.flush()
    return {"ahorros": f"{len(bolsillos)} bolsillos, {movs_creados} movimientos"}


def importar_prestamos(db: Session, cliente_id: int, ws) -> dict:
    count = 0
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, values_only=True):
        nombre = _safe_str(row[0]) if len(row) > 0 else None
        if not nombre:
            continue
        saldo = _safe_float(row[1]) if len(row) > 1 else None
        tasa = _safe_float(row[2]) if len(row) > 2 else None
        cuotas_pagadas_raw = _safe_str(row[3]) if len(row) > 3 else None
        cuota_mensual = _safe_float(row[4]) if len(row) > 4 else None

        if saldo is None:
            continue

        # Parsear cuotas_pagadas "043 de 360" → pagadas=43, totales=360
        cuotas_pagadas = None
        cuotas_totales = None
        if cuotas_pagadas_raw:
            partes = cuotas_pagadas_raw.replace("de", " ").split()
            nums = [p for p in partes if p.isdigit()]
            if len(nums) >= 2:
                cuotas_pagadas = int(nums[0])
                cuotas_totales = int(nums[1])

        existing = db.query(Prestamo).filter(
            Prestamo.cliente_id == cliente_id,
            Prestamo.nombre == nombre,
        ).first()
        if not existing:
            db.add(Prestamo(
                cliente_id=cliente_id,
                nombre=nombre,
                saldo_actual=saldo,
                tasa_interes=tasa,
                cuotas_pagadas=cuotas_pagadas,
                cuotas_totales=cuotas_totales,
                cuota_mensual=cuota_mensual,
                moneda=Moneda.CRC,
            ))
            count += 1
    db.flush()
    return {"prestamos": f"{count} importados"}


def importar_metas(db: Session, cliente_id: int, ws) -> dict:
    plazo_actual = Plazo.CORTO
    count = 0
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, values_only=True):
        nombre = _safe_str(row[0]) if len(row) > 0 else None
        if not nombre:
            continue
        nombre_upper = nombre.upper()
        if "CORTO PLAZO" in nombre_upper:
            plazo_actual = Plazo.CORTO
            continue
        if "MEDIANO PLAZO" in nombre_upper:
            plazo_actual = Plazo.MEDIANO
            continue
        if "LARGO PLAZO" in nombre_upper:
            plazo_actual = Plazo.LARGO
            continue

        anio = _safe_float(row[1]) if len(row) > 1 else None
        valor = _safe_float(row[2]) if len(row) > 2 else None
        en_progreso_raw = _safe_str(row[3]) if len(row) > 3 else None
        en_progreso = bool(en_progreso_raw and len(en_progreso_raw) > 1)

        existing = db.query(Meta).filter(Meta.cliente_id == cliente_id, Meta.nombre == nombre).first()
        if not existing:
            db.add(Meta(
                cliente_id=cliente_id,
                nombre=nombre,
                anio_objetivo=int(anio) if anio else None,
                valor_objetivo=valor,
                moneda=Moneda.CRC,
                plazo=plazo_actual,
                en_progreso=en_progreso,
            ))
            count += 1
    db.flush()
    return {"metas": f"{count} importadas"}


def importar_excel(db: Session, cliente_id: int, ruta: str) -> dict:
    wb = openpyxl.load_workbook(ruta, data_only=True)
    resumen: dict[str, object] = {}

    # Obtener asesor_id del cliente
    from app.models.cliente import Cliente
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise ValueError(f"Cliente {cliente_id} no encontrado")
    asesor_id = cliente.asesor_id

    hoja_map = {ws.title.strip(): ws for ws in wb.worksheets}

    for titulo, ws in hoja_map.items():
        titulo_norm = titulo.upper().strip()
        if "DIAGN" in titulo_norm:
            resumen.update(importar_diagnostico(db, cliente_id, ws))
        elif "RECOMENDACION" in titulo_norm:
            resumen.update(importar_recomendaciones(db, cliente_id, asesor_id, ws))
        elif "PRESUPUESTO 2026" in titulo_norm:
            resumen.update(importar_presupuesto(db, cliente_id, ws, 2026))
        elif "PRESUPUESTO 2025" in titulo_norm:
            resumen.update(importar_presupuesto(db, cliente_id, ws, 2025))
        elif "AHORROS" in titulo_norm or titulo_norm == "AHORROS":
            resumen.update(importar_ahorros(db, cliente_id, ws))
        elif "PRESTAMO" in titulo_norm:
            resumen.update(importar_prestamos(db, cliente_id, ws))
        elif "METAS" in titulo_norm:
            resumen.update(importar_metas(db, cliente_id, ws))

    db.commit()
    return resumen
