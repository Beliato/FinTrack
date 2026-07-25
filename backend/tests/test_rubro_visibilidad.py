"""Tests para ocultar/mostrar un rubro (soft-hide, conserva histórico)."""

from app.models.presupuesto import (
    CategoriaPresupuesto, NombreCategoria, Presupuesto, RubroPresupuesto, ValorMensual,
)
from app.models.usuario import Moneda


def _rubro(db, cliente_id, oculto=False):
    pres = Presupuesto(cliente_id=cliente_id, anio=2026, moneda=Moneda.CRC)
    db.add(pres); db.flush()
    cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.CREDITOS, orden=0)
    db.add(cat); db.flush()
    rub = RubroPresupuesto(categoria_id=cat.id, nombre="Préstamo casa", orden=0, oculto=oculto)
    db.add(rub); db.flush()
    db.add(ValorMensual(rubro_id=rub.id, mes=3, presupuestado=100000, ejecutado=100000))
    db.flush()
    return rub


class TestVisibilidadRubro:
    def test_ocultar_y_mostrar(self, client, db, cliente, asesor_headers):
        rub = _rubro(db, cliente.id)
        # Ocultar
        r = client.patch(f"/presupuesto/rubro/{rub.id}/visibilidad", json={"oculto": True}, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["oculto"] is True
        # Volver a mostrar
        r = client.patch(f"/presupuesto/rubro/{rub.id}/visibilidad", json={"oculto": False}, headers=asesor_headers)
        assert r.json()["oculto"] is False

    def test_presupuesto_out_incluye_oculto(self, client, db, cliente, asesor_headers):
        _rubro(db, cliente.id, oculto=True)
        r = client.get(f"/presupuesto/{cliente.id}/2026", headers=asesor_headers)
        assert r.status_code == 200
        rubros = [rb for cat in r.json()["categorias"] for rb in cat["rubros"]]
        assert any(rb["oculto"] is True for rb in rubros)

    def test_ocultar_conserva_datos_historicos(self, client, db, cliente, asesor_headers):
        # El resumen del mes sigue contando el rubro oculto (no altera el histórico).
        rub = _rubro(db, cliente.id, oculto=True)
        r = client.get(f"/presupuesto/{cliente.id}/2026/resumen", headers=asesor_headers)
        marzo = next(m for m in r.json()["meses"] if m["mes"] == 3)
        assert marzo["total_gastos"] == 100000

    def test_rubro_oculto_no_sale_en_transferencias(self, client, db, cliente, asesor_headers):
        from app.models.transferencia import PlanTransferencia
        rub = _rubro(db, cliente.id, oculto=True)
        db.add(PlanTransferencia(rubro_id=rub.id))
        db.flush()
        r = client.get(f"/transferencias/{cliente.id}/2026/3", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json() == []

    def test_otro_asesor_no_puede_ocultar(self, client, db, cliente, otro_asesor_headers):
        rub = _rubro(db, cliente.id)
        r = client.patch(f"/presupuesto/rubro/{rub.id}/visibilidad", json={"oculto": True}, headers=otro_asesor_headers)
        assert r.status_code == 403
