"""Tests de categorías personalizadas (nombre libre + tipo)."""

from app.models.presupuesto import (
    CategoriaPresupuesto, NombreCategoria, Presupuesto, RubroPresupuesto,
    TipoCategoria, ValorMensual,
)
from app.models.usuario import Moneda


def _pres(db, cliente_id, anio=2027):
    p = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(p); db.flush()
    return p


class TestModeloCategoria:
    def test_init_deriva_tipo_y_normaliza_nombre(self, db, cliente):
        p = _pres(db, cliente.id)
        ing = CategoriaPresupuesto(presupuesto_id=p.id, nombre=NombreCategoria.INGRESOS, orden=0)
        aho = CategoriaPresupuesto(presupuesto_id=p.id, nombre=NombreCategoria.AHORROS_PROVISIONES, orden=1)
        gasto = CategoriaPresupuesto(presupuesto_id=p.id, nombre="Bebé", orden=2)
        assert ing.tipo == TipoCategoria.INGRESO and ing.nombre == "INGRESOS"
        assert aho.tipo == TipoCategoria.AHORRO
        assert gasto.tipo == TipoCategoria.GASTO and gasto.nombre == "Bebé"

    def test_tipo_explicito_manda(self, db, cliente):
        p = _pres(db, cliente.id)
        cat = CategoriaPresupuesto(presupuesto_id=p.id, nombre="Mesada", tipo=TipoCategoria.INGRESO, orden=0)
        assert cat.tipo == TipoCategoria.INGRESO


class TestEndpointsCategoria:
    def test_crear_categoria_personalizada(self, client, db, cliente, asesor_headers):
        _pres(db, cliente.id, 2027)
        r = client.post(f"/presupuesto/{cliente.id}/2027/categoria",
                        json={"nombre": "Bebé", "tipo": "GASTO"}, headers=asesor_headers)
        assert r.status_code == 201
        assert r.json()["nombre"] == "Bebé"
        assert r.json()["tipo"] == "GASTO"
        pres = client.get(f"/presupuesto/{cliente.id}/2027", headers=asesor_headers).json()
        assert any(c["nombre"] == "Bebé" for c in pres["categorias"])

    def test_categoria_ingreso_cuenta_en_resumen(self, client, db, cliente, asesor_headers):
        p = _pres(db, cliente.id, 2027)
        cat = CategoriaPresupuesto(presupuesto_id=p.id, nombre="Mesada Abuela", tipo=TipoCategoria.INGRESO, orden=0)
        db.add(cat); db.flush()
        rub = RubroPresupuesto(categoria_id=cat.id, nombre="Aporte", orden=0)
        db.add(rub); db.flush()
        db.add(ValorMensual(rubro_id=rub.id, mes=1, presupuestado=50000, ejecutado=50000)); db.flush()
        r = client.get(f"/presupuesto/{cliente.id}/2027/resumen", headers=asesor_headers).json()
        enero = next(m for m in r["meses"] if m["mes"] == 1)
        assert enero["total_ingresos"] == 50000
        assert enero["total_gastos"] == 0

    def test_renombrar_categoria(self, client, db, cliente, asesor_headers):
        p = _pres(db, cliente.id, 2027)
        cat = CategoriaPresupuesto(presupuesto_id=p.id, nombre="Bebé", tipo=TipoCategoria.GASTO, orden=0)
        db.add(cat); db.flush()
        r = client.patch(f"/presupuesto/categoria/{cat.id}", json={"nombre": "Juli"}, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["nombre"] == "Juli"

    def test_duplicado_409(self, client, db, cliente, asesor_headers):
        p = _pres(db, cliente.id, 2027)
        db.add(CategoriaPresupuesto(presupuesto_id=p.id, nombre="Bebé", tipo=TipoCategoria.GASTO, orden=0)); db.flush()
        r = client.post(f"/presupuesto/{cliente.id}/2027/categoria",
                        json={"nombre": "bebé", "tipo": "GASTO"}, headers=asesor_headers)
        assert r.status_code == 409

    def test_sin_presupuesto_404(self, client, cliente, asesor_headers):
        r = client.post(f"/presupuesto/{cliente.id}/2099/categoria",
                        json={"nombre": "Bebé", "tipo": "GASTO"}, headers=asesor_headers)
        assert r.status_code == 404

    def test_otro_asesor_403(self, client, db, cliente, otro_asesor_headers):
        _pres(db, cliente.id, 2027)
        r = client.post(f"/presupuesto/{cliente.id}/2027/categoria",
                        json={"nombre": "Bebé", "tipo": "GASTO"}, headers=otro_asesor_headers)
        assert r.status_code == 403
