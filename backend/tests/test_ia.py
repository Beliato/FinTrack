"""Tests para los endpoints de IA (con el LLM mockeado)."""

from app.models.cierre import CierreMes
from app.models.presupuesto import (
    CategoriaPresupuesto, NombreCategoria, Presupuesto,
    RubroPresupuesto, ValorMensual,
)
from app.models.usuario import Moneda
from app.routers.ia import _contexto_cierre, _racha_cierres


# ── Helpers ───────────────────────────────────────────────────────────────────

def _crear_presupuesto(db, cliente_id, anio, estructura):
    """estructura: {NombreCategoria: {rubro: {mes: (presupuestado, ejecutado)}}}"""
    pres = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(pres); db.flush()
    orden = 0
    for nombre_cat, rubros in estructura.items():
        cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=nombre_cat, orden=orden)
        db.add(cat); db.flush()
        orden += 1
        for rubro_nombre, valores in rubros.items():
            rub = RubroPresupuesto(categoria_id=cat.id, nombre=rubro_nombre, orden=0)
            db.add(rub); db.flush()
            for mes, (pres_v, ejec_v) in valores.items():
                db.add(ValorMensual(rubro_id=rub.id, mes=mes, presupuestado=pres_v, ejecutado=ejec_v))
    db.flush()
    return pres


def _registrar_cierre(db, cliente_id, anio, mes, estado, ajustes=None):
    db.add(CierreMes(
        cliente_id=cliente_id, anio=anio, mes=mes, estado=estado,
        saldo=0, total_ingresos=0, total_ahorros=0, total_gastos=0,
        ajustes=ajustes or [],
    ))
    db.flush()


# ── Contexto del cierre ───────────────────────────────────────────────────────

class TestContextoCierre:
    def test_incluye_resumen_y_sobregirados(self, db, cliente):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.INGRESOS: {"Salario": {3: (500000, 500000)}},
            NombreCategoria.ALIMENTACION: {"Supermercado": {3: (100000, 150000)}},
        })
        ctx = _contexto_cierre(cliente.id, 2025, 3, db)
        assert ctx["estado"] == "SUPERAVIT"
        assert ctx["mes"] == "marzo"
        assert len(ctx["rubros_sobregirados"]) == 1
        assert ctx["rubros_sobregirados"][0]["rubro"] == "Supermercado"
        assert ctx["rubros_sobregirados"][0]["exceso"] == 50000

    def test_incluye_racha(self, db, cliente):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.INGRESOS: {"Salario": {4: (500000, 500000)}},
            NombreCategoria.VIVIENDA: {"Alquiler": {4: (200000, 180000)}},
        })
        _registrar_cierre(db, cliente.id, 2025, 2, "SUPERAVIT")
        _registrar_cierre(db, cliente.id, 2025, 3, "SUPERAVIT")
        ctx = _contexto_cierre(cliente.id, 2025, 4, db)
        assert ctx["racha_meses_mismo_resultado"] == 3

    def test_incluye_ajustes_si_ya_cerrado(self, db, cliente):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 180000)}},
        })
        _registrar_cierre(db, cliente.id, 2025, 3, "DEFICIT", ajustes=[{"rubro_id": 1}, {"rubro_id": 2}])
        ctx = _contexto_cierre(cliente.id, 2025, 3, db)
        assert ctx["ajustes_aplicados_mes_siguiente"] == 2


class TestRachaCierres:
    def test_sin_historial_es_uno(self, db, cliente):
        assert _racha_cierres(cliente.id, 2025, 3, "SUPERAVIT", db) == 1

    def test_corta_al_cambiar_estado(self, db, cliente):
        _registrar_cierre(db, cliente.id, 2025, 1, "DEFICIT")
        _registrar_cierre(db, cliente.id, 2025, 2, "SUPERAVIT")
        assert _racha_cierres(cliente.id, 2025, 3, "SUPERAVIT", db) == 2

    def test_cruza_el_anio(self, db, cliente):
        _registrar_cierre(db, cliente.id, 2024, 12, "DEFICIT")
        assert _racha_cierres(cliente.id, 2025, 1, "DEFICIT", db) == 2


# ── Endpoint ──────────────────────────────────────────────────────────────────

class TestEndpointAnalisisCierre:
    def test_genera_analisis(self, client, db, cliente, asesor_headers, monkeypatch):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.INGRESOS: {"Salario": {3: (500000, 500000)}},
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 180000)}},
        })
        capturado = {}

        def fake_llm(contexto):
            capturado.update(contexto)
            return "Cerraste marzo con superávit."

        monkeypatch.setattr("app.routers.ia.generar_analisis_cierre", fake_llm)
        r = client.post(f"/ia/{cliente.id}/2025/3/analisis-cierre", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["analisis"] == "Cerraste marzo con superávit."
        assert capturado["estado"] == "SUPERAVIT"

    def test_cliente_puede_generar(self, client, db, cliente, cliente_headers, monkeypatch):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 180000)}},
        })
        monkeypatch.setattr("app.routers.ia.generar_analisis_cierre", lambda c: "ok")
        r = client.post(f"/ia/{cliente.id}/2025/3/analisis-cierre", headers=cliente_headers)
        assert r.status_code == 200

    def test_sin_presupuesto_404(self, client, cliente, asesor_headers):
        r = client.post(f"/ia/{cliente.id}/2025/3/analisis-cierre", headers=asesor_headers)
        assert r.status_code == 404

    def test_otro_asesor_403(self, client, db, cliente, otro_asesor_headers):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 180000)}},
        })
        r = client.post(f"/ia/{cliente.id}/2025/3/analisis-cierre", headers=otro_asesor_headers)
        assert r.status_code == 403

    def test_sin_api_key_503(self, client, db, cliente, asesor_headers, monkeypatch):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 180000)}},
        })

        def sin_key(contexto):
            raise ValueError("DEEPSEEK_API_KEY no está configurada.")

        monkeypatch.setattr("app.routers.ia.generar_analisis_cierre", sin_key)
        r = client.post(f"/ia/{cliente.id}/2025/3/analisis-cierre", headers=asesor_headers)
        assert r.status_code == 503
