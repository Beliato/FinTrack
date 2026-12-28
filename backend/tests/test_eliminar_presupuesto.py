"""Tests para borrar un presupuesto completo de un año."""

from datetime import date

from app.models.ahorro import BolsilloAhorro, MovimientoAhorro
from app.models.cierre import CierreMes
from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto, NombreCategoria, Presupuesto,
    RubroPresupuesto, ValorMensual,
)
from app.models.transferencia import EjecucionTransferencia, PlanTransferencia
from app.models.usuario import Moneda


def _build(db, cliente_id, anio=2027):
    pres = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(pres); db.flush()
    cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.VIVIENDA, orden=0)
    db.add(cat); db.flush()
    rub = RubroPresupuesto(categoria_id=cat.id, nombre="Alquiler", orden=0)
    db.add(rub); db.flush()
    db.add(ValorMensual(rubro_id=rub.id, mes=1, presupuestado=100000, ejecutado=90000))
    # Movimiento con bolsillo + su espejo de ahorro (FK sin cascada).
    bol = BolsilloAhorro(cliente_id=cliente_id, nombre="Fondo", moneda=Moneda.CRC)
    db.add(bol); db.flush()
    mov = MovimientoPresupuesto(rubro_id=rub.id, mes=1, monto=50000, fecha=date(anio, 1, 5), bolsillo_id=bol.id)
    db.add(mov); db.flush()
    db.add(MovimientoAhorro(bolsillo_id=bol.id, fecha=date(anio, 1, 5), monto=50000, movimiento_presupuesto_id=mov.id))
    # Ruteo + ejecución.
    plan = PlanTransferencia(rubro_id=rub.id)
    db.add(plan); db.flush()
    db.add(EjecucionTransferencia(plan_id=plan.id, anio=anio, mes=1, efectuada=True))
    # Cierre del año.
    db.add(CierreMes(cliente_id=cliente_id, anio=anio, mes=1, estado="DEFICIT",
                     saldo=0, total_ingresos=0, total_ahorros=0, total_gastos=0, ajustes=[]))
    db.flush()
    return pres, rub, bol


class TestEliminarPresupuesto:
    def test_borra_todo_el_anio(self, client, db, cliente, asesor_headers):
        pres, rub, bol = _build(db, cliente.id, 2027)
        r = client.delete(f"/presupuesto/{cliente.id}/2027", headers=asesor_headers)
        assert r.status_code == 204
        assert db.query(Presupuesto).filter(Presupuesto.id == pres.id).first() is None
        assert db.query(RubroPresupuesto).filter(RubroPresupuesto.id == rub.id).first() is None
        assert db.query(PlanTransferencia).filter(PlanTransferencia.rubro_id == rub.id).first() is None
        assert db.query(MovimientoPresupuesto).filter(MovimientoPresupuesto.rubro_id == rub.id).all() == []
        assert db.query(CierreMes).filter(CierreMes.cliente_id == cliente.id, CierreMes.anio == 2027).first() is None
        # El bolsillo es del cliente y NO se borra; su movimiento espejo sí.
        assert db.query(BolsilloAhorro).filter(BolsilloAhorro.id == bol.id).first() is not None
        assert db.query(MovimientoAhorro).filter(MovimientoAhorro.bolsillo_id == bol.id).all() == []

    def test_no_afecta_otros_anios(self, client, db, cliente, asesor_headers):
        _build(db, cliente.id, 2026)
        _build(db, cliente.id, 2027)
        client.delete(f"/presupuesto/{cliente.id}/2027", headers=asesor_headers)
        assert db.query(Presupuesto).filter(Presupuesto.cliente_id == cliente.id, Presupuesto.anio == 2026).first() is not None

    def test_inexistente_404(self, client, cliente, asesor_headers):
        r = client.delete(f"/presupuesto/{cliente.id}/2099", headers=asesor_headers)
        assert r.status_code == 404

    def test_otro_asesor_403(self, client, db, cliente, otro_asesor_headers):
        _build(db, cliente.id, 2027)
        r = client.delete(f"/presupuesto/{cliente.id}/2027", headers=otro_asesor_headers)
        assert r.status_code == 403
