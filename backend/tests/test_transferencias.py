"""Tests del módulo de transferencias / pagos del mes."""

from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto, NombreCategoria, Presupuesto,
    RubroPresupuesto, ValorMensual,
)
from app.models.transferencia import (
    CuentaFinanciera, EjecucionTransferencia, PlanTransferencia, TipoCuenta,
)
from app.models.usuario import Moneda


# ── Helpers ───────────────────────────────────────────────────────────────────

def _rubro(db, cliente_id, anio=2026, mes=6, presupuestado=200000):
    pres = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(pres); db.flush()
    cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.VIVIENDA, orden=0)
    db.add(cat); db.flush()
    rub = RubroPresupuesto(categoria_id=cat.id, nombre="Alquiler", orden=0)
    db.add(rub); db.flush()
    db.add(ValorMensual(rubro_id=rub.id, mes=mes, presupuestado=presupuestado))
    db.flush()
    return rub


# ── Cuentas ───────────────────────────────────────────────────────────────────

class TestCuentas:
    def test_crud_basico(self, client, cliente, asesor_headers):
        # Crear
        r = client.post(f"/transferencias/{cliente.id}/cuentas",
                        json={"nombre": "BCR Caro", "tipo": "CORRIENTE", "moneda": "CRC"},
                        headers=asesor_headers)
        assert r.status_code == 201
        cuenta_id = r.json()["id"]
        # Listar
        r = client.get(f"/transferencias/{cliente.id}/cuentas", headers=asesor_headers)
        assert any(c["id"] == cuenta_id for c in r.json())
        # Actualizar
        r = client.put(f"/transferencias/{cliente.id}/cuentas/{cuenta_id}",
                       json={"nombre": "BCR Carito"}, headers=asesor_headers)
        assert r.json()["nombre"] == "BCR Carito"
        # Eliminar
        r = client.delete(f"/transferencias/{cliente.id}/cuentas/{cuenta_id}", headers=asesor_headers)
        assert r.status_code == 204

    def test_no_eliminar_cuenta_en_uso(self, client, db, cliente, asesor_headers):
        rub = _rubro(db, cliente.id)
        cuenta = CuentaFinanciera(cliente_id=cliente.id, nombre="Pago Directo")
        db.add(cuenta); db.flush()
        db.add(PlanTransferencia(rubro_id=rub.id, cuenta_destino_id=cuenta.id))
        db.flush()
        r = client.delete(f"/transferencias/{cliente.id}/cuentas/{cuenta.id}", headers=asesor_headers)
        assert r.status_code == 409

    def test_otro_asesor_no_lista(self, client, cliente, otro_asesor_headers):
        r = client.get(f"/transferencias/{cliente.id}/cuentas", headers=otro_asesor_headers)
        assert r.status_code == 403


# ── Ruteo por rubro ───────────────────────────────────────────────────────────

class TestPlan:
    def test_upsert_crea_y_actualiza(self, client, db, cliente, asesor_headers):
        rub = _rubro(db, cliente.id)
        origen = CuentaFinanciera(cliente_id=cliente.id, nombre="Bac Planilla Caro")
        destino = CuentaFinanciera(cliente_id=cliente.id, nombre="BCR Caro")
        db.add_all([origen, destino]); db.flush()

        r = client.put(f"/transferencias/{cliente.id}/plan/{rub.id}",
                       json={"cuenta_origen_id": origen.id, "cuenta_destino_id": destino.id, "dia_pago": 5},
                       headers=asesor_headers)
        assert r.status_code == 200
        plan_id = r.json()["plan_id"]

        # Re-upsert sobre el mismo rubro reutiliza el plan
        r2 = client.put(f"/transferencias/{cliente.id}/plan/{rub.id}",
                        json={"cuenta_origen_id": origen.id, "dia_pago": 10},
                        headers=asesor_headers)
        assert r2.json()["plan_id"] == plan_id

    def test_cuenta_de_otro_cliente_falla(self, client, db, cliente, otro_asesor, asesor_headers):
        from app.models.cliente import Cliente
        rub = _rubro(db, cliente.id)
        otro_cli = Cliente(usuario_id=otro_asesor.id, asesor_id=otro_asesor.id)
        db.add(otro_cli); db.flush()
        cuenta_ajena = CuentaFinanciera(cliente_id=otro_cli.id, nombre="Ajena")
        db.add(cuenta_ajena); db.flush()
        r = client.put(f"/transferencias/{cliente.id}/plan/{rub.id}",
                       json={"cuenta_origen_id": cuenta_ajena.id}, headers=asesor_headers)
        assert r.status_code == 403


# ── Checklist y write-through ─────────────────────────────────────────────────

class TestChecklist:
    def _setup_plan(self, db, cliente_id):
        rub = _rubro(db, cliente_id, presupuestado=200000)
        plan = PlanTransferencia(rubro_id=rub.id, dia_pago=5)
        db.add(plan); db.flush()
        return rub, plan

    def test_checklist_lista_filas(self, client, db, cliente, asesor_headers):
        rub, plan = self._setup_plan(db, cliente.id)
        r = client.get(f"/transferencias/{cliente.id}/2026/6", headers=asesor_headers)
        assert r.status_code == 200
        filas = r.json()
        assert len(filas) == 1
        assert filas[0]["rubro_nombre"] == "Alquiler"
        assert filas[0]["presupuestado"] == 200000
        assert filas[0]["efectuada"] is False
        assert filas[0]["monto_real"] is None

    def test_monto_real_alimenta_ejecutado(self, client, db, cliente, asesor_headers):
        rub, plan = self._setup_plan(db, cliente.id)
        r = client.patch(f"/transferencias/{cliente.id}/ejecucion/{plan.id}/2026/6",
                         json={"efectuada": True, "monto_real": 180000}, headers=asesor_headers)
        assert r.status_code == 200
        # El ejecutado del rubro/mes refleja el monto real
        valor = db.query(ValorMensual).filter(
            ValorMensual.rubro_id == rub.id, ValorMensual.mes == 6,
        ).first()
        assert float(valor.ejecutado) == 180000
        # Se creó exactamente un movimiento espejo
        movs = db.query(MovimientoPresupuesto).filter(MovimientoPresupuesto.rubro_id == rub.id).all()
        assert len(movs) == 1
        # Y la fila ahora muestra real + diferencia
        fila = client.get(f"/transferencias/{cliente.id}/2026/6", headers=asesor_headers).json()[0]
        assert fila["monto_real"] == 180000
        assert fila["diferencia"] == 20000

    def test_efectuada_sin_monto_no_crea_movimiento(self, client, db, cliente, asesor_headers):
        rub, plan = self._setup_plan(db, cliente.id)
        r = client.patch(f"/transferencias/{cliente.id}/ejecucion/{plan.id}/2026/6",
                         json={"efectuada": True}, headers=asesor_headers)
        assert r.status_code == 200
        movs = db.query(MovimientoPresupuesto).filter(MovimientoPresupuesto.rubro_id == rub.id).all()
        assert movs == []
        fila = client.get(f"/transferencias/{cliente.id}/2026/6", headers=asesor_headers).json()[0]
        assert fila["efectuada"] is True
        assert fila["monto_real"] is None

    def test_actualizar_y_limpiar_monto_real(self, client, db, cliente, asesor_headers):
        rub, plan = self._setup_plan(db, cliente.id)
        client.patch(f"/transferencias/{cliente.id}/ejecucion/{plan.id}/2026/6",
                     json={"monto_real": 180000}, headers=asesor_headers)
        # Actualizar el monto reusa el mismo movimiento (no duplica)
        client.patch(f"/transferencias/{cliente.id}/ejecucion/{plan.id}/2026/6",
                     json={"monto_real": 190000}, headers=asesor_headers)
        movs = db.query(MovimientoPresupuesto).filter(MovimientoPresupuesto.rubro_id == rub.id).all()
        assert len(movs) == 1
        assert float(movs[0].monto) == 190000
        # Limpiar el monto borra el movimiento y el ejecutado
        client.patch(f"/transferencias/{cliente.id}/ejecucion/{plan.id}/2026/6",
                     json={"monto_real": None}, headers=asesor_headers)
        movs = db.query(MovimientoPresupuesto).filter(MovimientoPresupuesto.rubro_id == rub.id).all()
        assert movs == []
        valor = db.query(ValorMensual).filter(
            ValorMensual.rubro_id == rub.id, ValorMensual.mes == 6,
        ).first()
        assert valor.ejecutado is None

    def test_otro_asesor_no_puede_marcar(self, client, db, cliente, otro_asesor_headers):
        rub, plan = self._setup_plan(db, cliente.id)
        r = client.patch(f"/transferencias/{cliente.id}/ejecucion/{plan.id}/2026/6",
                         json={"monto_real": 1000}, headers=otro_asesor_headers)
        assert r.status_code == 403

    def test_sin_presupuesto_devuelve_vacio(self, client, cliente, asesor_headers):
        r = client.get(f"/transferencias/{cliente.id}/2026/6", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json() == []


# ── Fondeo por cuenta origen (fase 2) ─────────────────────────────────────────

class TestFondeo:
    def test_cuenta_guarda_ingreso_mensual(self, client, cliente, asesor_headers):
        r = client.post(f"/transferencias/{cliente.id}/cuentas",
                        json={"nombre": "Bac Planilla Caro", "tipo": "PLANILLA", "ingreso_mensual": 1500000},
                        headers=asesor_headers)
        assert r.status_code == 201
        assert r.json()["ingreso_mensual"] == 1500000

    def test_fondeo_calcula_saldo(self, client, db, cliente, asesor_headers):
        rub = _rubro(db, cliente.id, presupuestado=200000)
        origen = CuentaFinanciera(cliente_id=cliente.id, nombre="Bac Planilla Caro", ingreso_mensual=500000)
        db.add(origen); db.flush()
        plan = PlanTransferencia(rubro_id=rub.id, cuenta_origen_id=origen.id)
        db.add(plan); db.flush()
        # Registrar un monto real distinto al presupuestado
        client.patch(f"/transferencias/{cliente.id}/ejecucion/{plan.id}/2026/6",
                     json={"monto_real": 180000}, headers=asesor_headers)

        r = client.get(f"/transferencias/{cliente.id}/2026/6/fondeo", headers=asesor_headers)
        assert r.status_code == 200
        data = r.json()
        assert len(data["cuentas"]) == 1
        fila = data["cuentas"][0]
        assert fila["ingreso"] == 500000
        assert fila["total_presupuestado"] == 200000
        assert fila["total_real"] == 180000
        assert fila["saldo_planificado"] == 300000   # 500000 - 200000
        assert fila["saldo_real"] == 320000           # 500000 - 180000
        assert data["saldo_neto_planificado"] == 300000
        assert data["saldo_neto_real"] == 320000

    def test_fondeo_sin_presupuesto(self, client, cliente, asesor_headers):
        r = client.get(f"/transferencias/{cliente.id}/2026/6/fondeo", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["cuentas"] == []

    def test_fondeo_otro_asesor_403(self, client, db, cliente, otro_asesor_headers):
        _rubro(db, cliente.id)
        r = client.get(f"/transferencias/{cliente.id}/2026/6/fondeo", headers=otro_asesor_headers)
        assert r.status_code == 403


# ── Pago real vs. solo movimiento de dinero ───────────────────────────────────

class TestCuentaComoGasto:
    def test_solo_movimiento_no_alimenta_ejecutado(self, client, db, cliente, asesor_headers):
        from app.models.presupuesto import MovimientoPresupuesto, ValorMensual
        rub = _rubro(db, cliente.id, presupuestado=200000)
        destino = CuentaFinanciera(cliente_id=cliente.id, nombre="BCR Caro", tipo=TipoCuenta.CORRIENTE)
        db.add(destino); db.flush()
        plan = PlanTransferencia(rubro_id=rub.id, cuenta_destino_id=destino.id, cuenta_como_gasto=False)
        db.add(plan); db.flush()

        r = client.patch(f"/transferencias/{cliente.id}/ejecucion/{plan.id}/2026/6",
                         json={"monto_real": 180000}, headers=asesor_headers)
        assert r.status_code == 200
        # No cuenta como gasto: sin movimiento, sin ejecutado
        assert db.query(MovimientoPresupuesto).filter(MovimientoPresupuesto.rubro_id == rub.id).all() == []
        valor = db.query(ValorMensual).filter(ValorMensual.rubro_id == rub.id, ValorMensual.mes == 6).first()
        assert valor.ejecutado is None
        # Pero el checklist sí lleva el monto real y la diferencia
        fila = client.get(f"/transferencias/{cliente.id}/2026/6", headers=asesor_headers).json()[0]
        assert fila["cuenta_como_gasto"] is False
        assert fila["monto_real"] == 180000
        assert fila["diferencia"] == 20000

    def test_default_no_gasto_para_cuenta_propia(self, client, db, cliente, asesor_headers):
        rub = _rubro(db, cliente.id)
        propio = CuentaFinanciera(cliente_id=cliente.id, nombre="BCR Caro", tipo=TipoCuenta.CORRIENTE)
        db.add(propio); db.flush()
        r = client.put(f"/transferencias/{cliente.id}/plan/{rub.id}",
                       json={"cuenta_destino_id": propio.id}, headers=asesor_headers)
        assert r.json()["cuenta_como_gasto"] is False

    def test_default_gasto_para_pago_directo(self, client, db, cliente, asesor_headers):
        rub = _rubro(db, cliente.id)
        pago = CuentaFinanciera(cliente_id=cliente.id, nombre="Pago Directo", tipo=TipoCuenta.PAGO_DIRECTO)
        db.add(pago); db.flush()
        r = client.put(f"/transferencias/{cliente.id}/plan/{rub.id}",
                       json={"cuenta_destino_id": pago.id}, headers=asesor_headers)
        assert r.json()["cuenta_como_gasto"] is True

    def test_cambiar_a_movimiento_borra_el_ejecutado(self, client, db, cliente, asesor_headers):
        from app.models.presupuesto import MovimientoPresupuesto, ValorMensual
        rub = _rubro(db, cliente.id, presupuestado=200000)
        plan = PlanTransferencia(rubro_id=rub.id, cuenta_como_gasto=True)
        db.add(plan); db.flush()
        client.patch(f"/transferencias/{cliente.id}/ejecucion/{plan.id}/2026/6",
                     json={"monto_real": 180000}, headers=asesor_headers)
        assert len(db.query(MovimientoPresupuesto).filter(MovimientoPresupuesto.rubro_id == rub.id).all()) == 1

        # Reclasificar como "solo movimiento" → se limpia el movimiento y el ejecutado
        client.put(f"/transferencias/{cliente.id}/plan/{rub.id}",
                   json={"cuenta_como_gasto": False}, headers=asesor_headers)
        db.expire_all()
        assert db.query(MovimientoPresupuesto).filter(MovimientoPresupuesto.rubro_id == rub.id).all() == []
        valor = db.query(ValorMensual).filter(ValorMensual.rubro_id == rub.id, ValorMensual.mes == 6).first()
        assert valor.ejecutado is None
