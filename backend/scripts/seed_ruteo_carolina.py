"""
Pre-llenado del ruteo de transferencias de Carolina Vargas a partir de su hoja
de Excel "Plan de transferencias".

Hace match entre cada fila de la hoja y los rubros que ya existen en la BD
(que NO se llaman exactamente igual), usando un mapa de alias explícito +
un fuzzy de respaldo por tokens. Crea las cuentas, configura el ruteo
(origen → destino + día) y reporta lo que no logre resolver con confianza
para que se ajuste a mano en la pantalla "Ruteo por rubro".

Uso:
  cd backend
  python scripts/seed_ruteo_carolina.py            # aplica
  python scripts/seed_ruteo_carolina.py --dry-run  # solo reporta

Parámetros por entorno:
  CAROLINA_EMAIL (default carolina@fintrack.com)
  RUTEO_ANIO     (default 2026)
"""
import os
import sys
import unicodedata
from pathlib import Path

# La consola de Windows (cp1252) no imprime emojis; forzamos UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import SessionLocal
from app.models import Cliente, Usuario
from app.models.presupuesto import Presupuesto
from app.models.transferencia import CuentaFinanciera, PlanTransferencia, TipoCuenta
from app.models.usuario import Moneda

CAROLINA_EMAIL = os.getenv("CAROLINA_EMAIL", "carolina@fintrack.com")
ANIO = int(os.getenv("RUTEO_ANIO", "2026"))
DRY_RUN = "--dry-run" in sys.argv

# ── Cuentas (nombre → tipo, moneda) ──────────────────────────────────────────
CUENTAS = {
    "Bac Planilla Caro": (TipoCuenta.PLANILLA, Moneda.CRC),
    "Bac Planilla Migue 15": (TipoCuenta.PLANILLA, Moneda.CRC),
    "Bac Planilla Migue 30": (TipoCuenta.PLANILLA, Moneda.CRC),
    "BCR Caro": (TipoCuenta.CORRIENTE, Moneda.CRC),
    "BCR Migue colones": (TipoCuenta.CORRIENTE, Moneda.CRC),
    "BCR Migue dólares": (TipoCuenta.CORRIENTE, Moneda.USD),
    "Bac Colones Migue": (TipoCuenta.CORRIENTE, Moneda.CRC),
    "BAC Ahorro Colones Casa": (TipoCuenta.AHORRO, Moneda.CRC),
    "Pago Directo": (TipoCuenta.PAGO_DIRECTO, Moneda.CRC),
    "Connect Miles": (TipoCuenta.TARJETA, Moneda.CRC),
    "Amex Migue": (TipoCuenta.TARJETA, Moneda.CRC),
    "Popular Migue": (TipoCuenta.CORRIENTE, Moneda.CRC),
    "Efectivo": (TipoCuenta.EFECTIVO, Moneda.CRC),
}

# ── Filas de la hoja: (rubro_excel, origen, destino, dia) ─────────────────────
FILAS = [
    ("Caro Personal", "Bac Planilla Caro", "BCR Caro", 2),
    ("Cuota INVU", "Bac Planilla Caro", "BCR Caro", 10),
    ("Artola: comunitario y casita CYM", "Bac Planilla Caro", "BCR Caro", 1),
    ("Mantenimiento HRV", "Bac Planilla Caro", "BCR Migue colones", 2),
    ("Mantenimiento Casa", "Bac Planilla Caro", "BCR Migue colones", 2),
    ("Cuota Condominio", "Bac Planilla Caro", "BAC Ahorro Colones Casa", 5),
    ("Agua", "Bac Planilla Caro", "BAC Ahorro Colones Casa", 26),
    ("Internet Kolbi", "Bac Planilla Caro", "Pago Directo", 10),
    ("Luz", "Bac Planilla Caro", "Pago Directo", 12),
    ("Celular Carito", "Bac Planilla Caro", "Pago Directo", 2),
    ("Prestamo Casa", "Bac Planilla Caro", "Pago Directo", 21),
    ("Gimnasio", "Bac Planilla Caro", "Bac Colones Migue", 4),
    ("Totoro y Luna", "Bac Planilla Migue 15", "BCR Migue colones", 2),
    ("Ahorro para pagar INVU", "Bac Planilla Migue 15", "BCR Migue colones", 2),
    ("Mantenimiento RAV4", "Bac Planilla Migue 15", "Connect Miles", None),
    ("Fondo de Paz", "Bac Planilla Migue 15", "BCR Migue colones", None),
    ("Ahorro para liquidación doña Lucy", "Bac Planilla Migue 15", "BCR Migue colones", None),
    ("Ahorro para marchamos", "Bac Planilla Migue 15", "BCR Migue colones", None),
    ("Makeover Sala", "Bac Planilla Migue 15", "BCR Migue dólares", None),
    ("Viajes y Paseos", "Bac Planilla Migue 15", "BCR Migue dólares", None),
    ("BP (Vale, seguros)", "Bac Planilla Migue 15", "Popular Migue", 5),
    ("Apple", "Bac Planilla Migue 15", "Connect Miles", 2),
    ("Seguro Tarjeta Connect Miles", "Bac Planilla Migue 15", "Connect Miles", 17),
    ("Comida", "Bac Planilla Migue 15", "Connect Miles", 17),
    ("Farmacia", "Bac Planilla Migue 15", "Connect Miles", 17),
    ("Carnes", "Bac Planilla Migue 15", "Bac Colones Migue", 17),
    ("Celular Migue", "Bac Planilla Migue 15", "Bac Colones Migue", 21),
    ("AMEX: Compass (peajes, parqueos)", "Bac Planilla Migue 15", "Bac Colones Migue", 20),
    ("Administacion Compass", "Bac Planilla Migue 15", "Bac Colones Migue", 10),
    ("Limpieza Casa Luci", "Bac Planilla Migue 30", "Efectivo", None),
    ("Lavada de Carro", "Bac Planilla Migue 30", "Bac Colones Migue", None),
    ("Migue Personal", "Bac Planilla Migue 30", "Bac Colones Migue", 2),
    ("Zacate", "Bac Planilla Migue 30", "Bac Colones Migue", 15),
    ("aldeas infantiles", "Bac Planilla Migue 30", "Bac Colones Migue", None),
    ("CPIC", "Bac Planilla Migue 30", "Bac Colones Migue", 15),
    ("Seguro INS RAV4", "Bac Planilla Migue 30", "Bac Colones Migue", None),
    ("Gasolina", "Bac Planilla Migue 30", "Connect Miles", 17),
    ("Disney plus", "Bac Planilla Migue 30", "Amex Migue", 30),
]

# ── Mapa de alias: rubro_excel → (CATEGORIA, nombre del rubro en la BD) ───────
# La categoría desambigua nombres repetidos (p.ej. MANTENIMIENTOS CASA existe en
# AHORROS_PROVISIONES y en VIVIENDA).
ALIAS = {
    "Caro Personal": ("OTROS", "MESADA CAROLINA"),
    "Cuota INVU": ("CREDITOS", "AHORRO Y CREDITO - INVU"),
    "Artola: comunitario y casita CYM": ("AHORROS_PROVISIONES", "LOTE ARTOLA comunitario"),
    "Mantenimiento HRV": ("MOVILIDAD", "MANTENIMIENTOS VEHÍCULOS"),
    "Mantenimiento Casa": ("VIVIENDA", "MANTENIMIENTOS CASA"),
    "Cuota Condominio": ("VIVIENDA", "CUOTA CONDOMINIO"),
    "Agua": ("SERVICIOS", "AGUA"),
    "Internet Kolbi": ("SERVICIOS", "INTERNET"),
    "Luz": ("SERVICIOS", "ENERGIA"),
    "Celular Carito": ("SERVICIOS", "CELULAR CAROLINA"),
    "Prestamo Casa": ("CREDITOS", "HIPOTECARIO CASA - BANCO POPULAR"),
    "Gimnasio": ("RECREACION", "GIMNASIO"),
    "Totoro y Luna": ("AHORROS_PROVISIONES", "TOTORO Y LUNA"),
    "Ahorro para pagar INVU": ("AHORROS_PROVISIONES", "INVU"),
    "Mantenimiento RAV4": ("MOVILIDAD", "MANTENIMIENTOS VEHÍCULOS"),
    "Fondo de Paz": ("AHORROS_PROVISIONES", "FONDO PAZ"),
    "Ahorro para liquidación doña Lucy": ("AHORROS_PROVISIONES", "AGUINALDO Y LIQUIDACION LUCIA"),
    "Ahorro para marchamos": ("AHORROS_PROVISIONES", "MARCHAMOS"),
    "Viajes y Paseos": ("AHORROS_PROVISIONES", "VIAJES Y PASEOS"),
    "BP (Vale, seguros)": ("OTROS", "PAGO MINIMO TARJETA BANCO POPULAR"),
    "Apple": ("OTROS", "APPLE STORAGE: CONNECT MILES"),
    "Seguro Tarjeta Connect Miles": ("OTROS", "SEGUROS CUENTAS Y CONNECT MILES"),
    "Comida": ("ALIMENTACION", "SUPERMERCADO"),
    "Farmacia": ("MEDICINA", "FARMACIA"),
    "Carnes": ("ALIMENTACION", "CARNES"),
    "Celular Migue": ("SERVICIOS", "CELULAR MIGUEL"),
    "AMEX: Compass (peajes, parqueos)": ("MOVILIDAD", "PARQUEOS, COMPASS, PEAJES"),
    "Administacion Compass": ("MOVILIDAD", "PARQUEOS, COMPASS, PEAJES"),
    "Lavada de Carro": ("MOVILIDAD", "LAVADO"),
    "Migue Personal": ("OTROS", "MESADA MIGUEL"),
    "Zacate": ("VIVIENDA", "ZACATE"),
    "aldeas infantiles": ("REGALOS", "ALDEAS INFANTILES"),
    "CPIC": ("OTROS", "CPIC"),
    "Seguro INS RAV4": ("MOVILIDAD", "SEGURO INS RAV4"),
    "Gasolina": ("MOVILIDAD", "GASOLINA"),
    "Disney plus": ("RECREACION", "DISNEY PLUS"),
    # Sin match claro contra el presupuesto actual:
    # "Makeover Sala", "Limpieza Casa Luci"
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return " ".join("".join(c if c.isalnum() else " " for c in s.lower()).split())


def fuzzy_score(a: str, b: str) -> float:
    ta, tb = set(norm(a).split()), set(norm(b).split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def seed():
    db = SessionLocal()
    try:
        usuario = db.query(Usuario).filter(Usuario.email == CAROLINA_EMAIL).first()
        if not usuario:
            print(f"❌ No existe el usuario {CAROLINA_EMAIL}. Corré primero seed_carolina.py")
            return
        cliente = db.query(Cliente).filter(Cliente.usuario_id == usuario.id).first()
        presupuesto = db.query(Presupuesto).filter(
            Presupuesto.cliente_id == cliente.id, Presupuesto.anio == ANIO,
        ).first()
        if not presupuesto:
            print(f"❌ {usuario.nombre} no tiene presupuesto {ANIO}.")
            return

        print(f"Cliente: {usuario.nombre} (id {cliente.id}) · presupuesto {ANIO}")
        print(f"Modo: {'DRY-RUN (no escribe)' if DRY_RUN else 'APLICAR'}\n")

        # Índice de rubros: (categoria, norm(nombre)) → rubro, y norm(nombre) → [rubros]
        por_cat_nombre: dict[tuple[str, str], object] = {}
        por_nombre: dict[str, list] = {}
        for cat in presupuesto.categorias:
            cat_val = cat.nombre.value if hasattr(cat.nombre, "value") else cat.nombre
            for r in cat.rubros:
                por_cat_nombre[(cat_val, norm(r.nombre))] = r
                por_nombre.setdefault(norm(r.nombre), []).append(r)

        # Crear cuentas (idempotente por nombre).
        cuentas_db: dict[str, CuentaFinanciera] = {}
        for nombre, (tipo, moneda) in CUENTAS.items():
            c = db.query(CuentaFinanciera).filter(
                CuentaFinanciera.cliente_id == cliente.id, CuentaFinanciera.nombre == nombre,
            ).first()
            if not c:
                c = CuentaFinanciera(cliente_id=cliente.id, nombre=nombre, tipo=tipo, moneda=moneda)
                if not DRY_RUN:
                    db.add(c); db.flush()
            cuentas_db[nombre] = c
        print(f"Cuentas: {len(CUENTAS)} ({'creadas/aseguradas' if not DRY_RUN else 'simuladas'})\n")

        matched, fuzzy, conflicto, sin_match = [], [], [], []
        rubros_usados: dict[int, str] = {}

        for rubro_excel, origen, destino, dia in FILAS:
            rubro = None
            via = ""
            if rubro_excel in ALIAS:
                cat_obj, nombre_obj = ALIAS[rubro_excel]
                rubro = por_cat_nombre.get((cat_obj, norm(nombre_obj)))
                via = "alias"
            if rubro is None:
                # Fuzzy: mejor rubro por solapamiento de tokens.
                mejor, mejor_sc = None, 0.0
                for r_list in por_nombre.values():
                    for r in r_list:
                        sc = fuzzy_score(rubro_excel, r.nombre)
                        if sc > mejor_sc:
                            mejor, mejor_sc = r, sc
                if mejor and mejor_sc >= 0.5:
                    rubro, via = mejor, f"fuzzy {mejor_sc:.2f}"

            if rubro is None:
                sin_match.append(rubro_excel)
                continue

            if rubro.id in rubros_usados:
                conflicto.append((rubro_excel, rubro.nombre, rubros_usados[rubro.id]))
                continue
            rubros_usados[rubro.id] = rubro_excel

            (matched if via == "alias" else fuzzy).append((rubro_excel, rubro.nombre, via))

            if not DRY_RUN:
                plan = db.query(PlanTransferencia).filter(PlanTransferencia.rubro_id == rubro.id).first()
                if plan is None:
                    plan = PlanTransferencia(rubro_id=rubro.id)
                    db.add(plan)
                plan.cuenta_origen_id = cuentas_db[origen].id if origen in cuentas_db else None
                plan.cuenta_destino_id = cuentas_db[destino].id if destino in cuentas_db else None
                plan.dia_pago = dia
                # Default inteligente: destino cuenta propia/ahorro = solo movimiento.
                dest = cuentas_db.get(destino)
                plan.cuenta_como_gasto = (
                    dest.tipo not in (TipoCuenta.PLANILLA, TipoCuenta.CORRIENTE, TipoCuenta.AHORRO)
                    if dest else True
                )

        if not DRY_RUN:
            db.commit()

        # Reporte
        print(f"✅ Match exacto (alias): {len(matched)}")
        for ex, db_n, _ in matched:
            print(f"   {ex:38s} → {db_n}")
        if fuzzy:
            print(f"\n≈ Match aproximado (revisar): {len(fuzzy)}")
            for ex, db_n, via in fuzzy:
                print(f"   {ex:38s} → {db_n}  [{via}]")
        if conflicto:
            print(f"\n⚠ Conflicto (rubro ya usado por otra fila — v1 es 1 ruteo por rubro): {len(conflicto)}")
            for ex, db_n, prev in conflicto:
                print(f"   {ex:38s} → {db_n}  (ya tomado por '{prev}')")
        if sin_match:
            print(f"\n✗ Sin match (configurar a mano o crear el rubro): {len(sin_match)}")
            for ex in sin_match:
                print(f"   {ex}")

        print(f"\nTotal filas: {len(FILAS)} · ruteadas: {len(matched) + len(fuzzy)}")
        if DRY_RUN:
            print("\n(DRY-RUN: no se escribió nada. Quitá --dry-run para aplicar.)")
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
