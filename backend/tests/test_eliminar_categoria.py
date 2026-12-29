"""Tests para borrar una categoría (vacía o con rubros)."""

from datetime import date

from app.models.ahorro import BolsilloAhorro, MovimientoAhorro
from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto, NombreCategoria, Presupuesto,
    RubroPresupuesto, ValorMensual,
)
from app.models.transferencia import PlanTransferencia
from app.models.usuario import Moneda


def _pres(db, cliente_id, anio=2027):
    p = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(p); db.flush()
    return p


class TestEliminarCategoria:
    def test_borra_categoria_vacia(self, client, db, cliente, asesor_headers):
        p = _pres(db, cliente.id)
        cat = CategoriaPresupuesto(presupuesto_id=p.id, nombre="Vacía", orden=0)
        db.add(cat); db.flush()
        r = client.delete(f"/presupuesto/categoria/{cat.id}", headers=asesor_headers)
        assert r.status_code == 204
        assert db.query(CategoriaPresupuesto).filter(CategoriaPresupuesto.id == cat.id).first() is None

    def test_borra_categoria_con_rubros_e_historico(self, client, db, cliente, asesor_headers):
        p = _pres(db, cliente.id)
        cat = CategoriaPresupuesto(presupuesto_id=p.id, nombre=NombreCategoria.MASCOTAS, orden=0)
        db.add(cat); db.flush()
        rub = RubroPresupuesto(categoria_id=cat.id, nombre="Veterinario", orden=0)
        db.add(rub); db.flush()
        db.add(ValorMensual(rubro_id=rub.id, mes=1, presupuestado=10000, ejecutado=9000))
        bol = BolsilloAhorro(cliente_id=cliente.id, nombre="Fondo", moneda=Moneda.CRC)
        db.add(bol); db.flush()
        mov = MovimientoPresupuesto(rubro_id=rub.id, mes=1, monto=9000, fecha=date(2027, 1, 5), bolsillo_id=bol.id)
        db.add(mov); db.flush()
        db.add(MovimientoAhorro(bolsillo_id=bol.id, fecha=date(2027, 1, 5), monto=9000, movimiento_presupuesto_id=mov.id))
        db.add(PlanTransferencia(rubro_id=rub.id))
        db.flush()

        r = client.delete(f"/presupuesto/categoria/{cat.id}", headers=asesor_headers)
        assert r.status_code == 204
        assert db.query(CategoriaPresupuesto).filter(CategoriaPresupuesto.id == cat.id).first() is None
        assert db.query(RubroPresupuesto).filter(RubroPresupuesto.id == rub.id).first() is None
        assert db.query(PlanTransferencia).filter(PlanTransferencia.rubro_id == rub.id).first() is None
        assert db.query(MovimientoAhorro).filter(MovimientoAhorro.bolsillo_id == bol.id).all() == []
        # El bolsillo es del cliente y NO se borra.
        assert db.query(BolsilloAhorro).filter(BolsilloAhorro.id == bol.id).first() is not None

    def test_no_afecta_otras_categorias(self, client, db, cliente, asesor_headers):
        p = _pres(db, cliente.id)
        c1 = CategoriaPresupuesto(presupuesto_id=p.id, nombre="Una", orden=0)
        c2 = CategoriaPresupuesto(presupuesto_id=p.id, nombre="Otra", orden=1)
        db.add_all([c1, c2]); db.flush()
        client.delete(f"/presupuesto/categoria/{c1.id}", headers=asesor_headers)
        assert db.query(CategoriaPresupuesto).filter(CategoriaPresupuesto.id == c2.id).first() is not None

    def test_inexistente_404(self, client, cliente, asesor_headers):
        r = client.delete("/presupuesto/categoria/999999", headers=asesor_headers)
        assert r.status_code == 404

    def test_otro_asesor_403(self, client, db, cliente, otro_asesor_headers):
        p = _pres(db, cliente.id)
        cat = CategoriaPresupuesto(presupuesto_id=p.id, nombre="Vacía", orden=0)
        db.add(cat); db.flush()
        r = client.delete(f"/presupuesto/categoria/{cat.id}", headers=otro_asesor_headers)
        assert r.status_code == 403
