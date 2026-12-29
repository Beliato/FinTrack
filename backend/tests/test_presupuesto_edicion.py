"""Tests de edición del presupuesto: propagar monto y renombrar rubro."""

from app.models.presupuesto import (
    CategoriaPresupuesto, NombreCategoria, Presupuesto, RubroPresupuesto, ValorMensual,
)
from app.models.usuario import Moneda


def _rubro(db, cliente_id, anio=2027):
    pres = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(pres); db.flush()
    cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.MASCOTAS, orden=0)
    db.add(cat); db.flush()
    rub = RubroPresupuesto(categoria_id=cat.id, nombre="Firulais", orden=0)
    db.add(rub); db.flush()
    return rub


def _valores(db, rubro_id):
    return {v.mes: (float(v.presupuestado) if v.presupuestado is not None else None)
            for v in db.query(ValorMensual).filter(ValorMensual.rubro_id == rubro_id).all()}


class TestPropagarPresupuestado:
    def test_propaga_desde_un_mes(self, client, db, cliente, asesor_headers):
        rub = _rubro(db, cliente.id)
        r = client.patch(f"/presupuesto/presupuestado/{rub.id}/propagar/3",
                         json={"presupuestado": 10000}, headers=asesor_headers)
        assert r.status_code == 200
        vals = _valores(db, rub.id)
        # meses 3..12 en 10000, nada en 1 y 2
        for m in range(3, 13):
            assert vals[m] == 10000
        assert 1 not in vals and 2 not in vals

    def test_propaga_desde_enero_pisa_existentes(self, client, db, cliente, asesor_headers):
        rub = _rubro(db, cliente.id)
        db.add(ValorMensual(rubro_id=rub.id, mes=1, presupuestado=5000))
        db.add(ValorMensual(rubro_id=rub.id, mes=6, presupuestado=7000, ejecutado=6500))
        db.flush()
        client.patch(f"/presupuesto/presupuestado/{rub.id}/propagar/1",
                     json={"presupuestado": 12000}, headers=asesor_headers)
        vals = _valores(db, rub.id)
        for m in range(1, 13):
            assert vals[m] == 12000
        # el ejecutado de junio no se toca
        v6 = db.query(ValorMensual).filter(ValorMensual.rubro_id == rub.id, ValorMensual.mes == 6).first()
        assert float(v6.ejecutado) == 6500

    def test_otro_asesor_403(self, client, db, cliente, otro_asesor_headers):
        rub = _rubro(db, cliente.id)
        r = client.patch(f"/presupuesto/presupuestado/{rub.id}/propagar/1",
                         json={"presupuestado": 1000}, headers=otro_asesor_headers)
        assert r.status_code == 403


class TestRenombrarRubro:
    def test_renombra(self, client, db, cliente, asesor_headers):
        rub = _rubro(db, cliente.id)
        r = client.patch(f"/presupuesto/rubro/{rub.id}", json={"nombre": "Luna"}, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["nombre"] == "Luna"
        db.refresh(rub)
        assert rub.nombre == "Luna"

    def test_no_pisa_la_ruta_de_visibilidad(self, client, db, cliente, asesor_headers):
        # PATCH /rubro/{id}/visibilidad sigue funcionando aparte del rename.
        rub = _rubro(db, cliente.id)
        r = client.patch(f"/presupuesto/rubro/{rub.id}/visibilidad", json={"oculto": True}, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["oculto"] is True

    def test_otro_asesor_403(self, client, db, cliente, otro_asesor_headers):
        rub = _rubro(db, cliente.id)
        r = client.patch(f"/presupuesto/rubro/{rub.id}", json={"nombre": "X"}, headers=otro_asesor_headers)
        assert r.status_code == 403
