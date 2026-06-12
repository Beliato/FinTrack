"""Tests para el cierre de mes (servicio y endpoints /cierre)."""

from app.models.presupuesto import (
    CategoriaPresupuesto, NombreCategoria, Presupuesto,
    RubroPresupuesto, ValorMensual,
)
from app.models.usuario import Moneda
from app.services.cierre_service import analizar_cierre, mes_siguiente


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


# ── mes_siguiente ─────────────────────────────────────────────────────────────

class TestMesSiguiente:
    def test_mes_normal(self):
        assert mes_siguiente(2025, 3) == (2025, 4)

    def test_rollover_diciembre(self):
        assert mes_siguiente(2025, 12) == (2026, 1)


# ── analizar_cierre (servicio puro) ───────────────────────────────────────────

class TestAnalizarCierre:
    def test_superavit(self, db, cliente):
        pres = _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.INGRESOS: {"Salario": {3: (500000, 500000)}},
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 180000)}},
        })
        r = analizar_cierre([pres], 2025, 3)
        assert r["resumen"]["estado"] == "SUPERAVIT"
        assert r["resumen"]["monto"] == 320000  # 500000 - 180000

    def test_deficit(self, db, cliente):
        pres = _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.INGRESOS: {"Salario": {3: (300000, 300000)}},
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 400000)}},
        })
        r = analizar_cierre([pres], 2025, 3)
        assert r["resumen"]["estado"] == "DEFICIT"
        assert r["resumen"]["monto"] == 100000

    def test_detecta_sobregiro(self, db, cliente):
        pres = _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.ALIMENTACION: {
                "Supermercado": {3: (100000, 150000)},  # sobregiro
                "Sodas": {3: (50000, 30000)},           # ok
            },
        })
        r = analizar_cierre([pres], 2025, 3)
        ajustes = {a["rubro_nombre"]: a for a in r["ajustes"]}
        assert ajustes["Supermercado"]["sobregiro"] is True
        assert ajustes["Supermercado"]["exceso"] == 50000
        assert ajustes["Sodas"]["sobregiro"] is False

    def test_ingresos_y_ahorros_excluidos_de_ajustes(self, db, cliente):
        pres = _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.INGRESOS: {"Salario": {3: (500000, 500000)}},
            NombreCategoria.AHORROS_PROVISIONES: {"Emergencia": {3: (50000, 50000)}},
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 200000)}},
        })
        r = analizar_cierre([pres], 2025, 3)
        nombres = {a["rubro_nombre"] for a in r["ajustes"]}
        assert nombres == {"Alquiler"}

    def test_mes_siguiente_en_respuesta(self, db, cliente):
        pres = _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {12: (200000, 200000)}},
        })
        r = analizar_cierre([pres], 2025, 12)
        assert r["anio_siguiente"] == 2026
        assert r["mes_siguiente"] == 1

    def test_valor_sugerido_usa_historico(self, db, cliente):
        pres = _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {
                1: (200000, 200000), 2: (200000, 210000), 3: (200000, 220000),
            }},
        })
        r = analizar_cierre([pres], 2025, 3)
        aj = r["ajustes"][0]
        # Sugerido se basa en el histórico ejecutado (~200k-220k), no en 0.
        assert aj["valor_sugerido"] > 0
        assert aj["n_datos"] == 3


# ── Endpoints ─────────────────────────────────────────────────────────────────

class TestEndpointCierre:
    def test_sin_presupuestos_404(self, client, cliente, asesor_headers):
        r = client.get(f"/cierre/{cliente.id}?anio=2025&mes=3", headers=asesor_headers)
        assert r.status_code == 404

    def test_anio_sin_presupuesto_404(self, client, db, cliente, asesor_headers):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 200000)}},
        })
        r = client.get(f"/cierre/{cliente.id}?anio=2099&mes=3", headers=asesor_headers)
        assert r.status_code == 404

    def test_obtener_cierre_ok(self, client, db, cliente, asesor_headers):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.INGRESOS: {"Salario": {3: (500000, 500000)}},
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 180000)}},
        })
        r = client.get(f"/cierre/{cliente.id}?anio=2025&mes=3", headers=asesor_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["resumen"]["estado"] == "SUPERAVIT"
        assert isinstance(data["ajustes"], list)

    def test_cliente_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="z@z.com", hashed_password=hash_password("x"), nombre="Z",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        r = client.get(f"/cierre/{c.id}?anio=2025&mes=1", headers=cliente_headers)
        assert r.status_code == 403

    def test_aplicar_actualiza_presupuestado(self, client, db, cliente, asesor_headers):
        pres = _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 220000)}},
        })
        rubro = pres.categorias[0].rubros[0]
        r = client.post(
            f"/cierre/{cliente.id}/aplicar",
            headers=asesor_headers,
            json={
                "anio": 2025,
                "mes": 3,
                "ajustes": [{"rubro_id": rubro.id, "nuevo_valor": 230000}],
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert data["aplicados"] == 1
        assert data["anio_destino"] == 2025
        assert data["mes_destino"] == 4
        assert data["presupuesto_creado"] is False
        valor = db.query(ValorMensual).filter(
            ValorMensual.rubro_id == rubro.id, ValorMensual.mes == 4
        ).first()
        assert valor is not None
        assert float(valor.presupuestado) == 230000

    def test_aplicar_rubro_de_otro_cliente_403(self, client, db, cliente, asesor, asesor_headers):
        from app.models.cliente import Cliente
        from app.models.usuario import Usuario, Rol
        from app.core.security import hash_password
        # El cliente principal tiene su propio presupuesto.
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 200000)}},
        })
        # Otro cliente del mismo asesor con su propio rubro.
        u = Usuario(email="o@o.com", hashed_password=hash_password("x"), nombre="O",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c2 = Cliente(usuario_id=u.id, asesor_id=asesor.id)
        db.add(c2); db.flush()
        pres2 = _crear_presupuesto(db, c2.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 200000)}},
        })
        rubro_ajeno = pres2.categorias[0].rubros[0]
        r = client.post(
            f"/cierre/{cliente.id}/aplicar",
            headers=asesor_headers,
            json={
                "anio": 2025,
                "mes": 3,
                "ajustes": [{"rubro_id": rubro_ajeno.id, "nuevo_valor": 1}],
            },
        )
        assert r.status_code == 403

    def test_aplicar_registra_historial(self, client, db, cliente, asesor_headers):
        pres = _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.INGRESOS: {"Salario": {3: (500000, 500000)}},
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 180000)}},
        })
        rubro = pres.categorias[1].rubros[0]
        client.post(
            f"/cierre/{cliente.id}/aplicar",
            headers=asesor_headers,
            json={"anio": 2025, "mes": 3,
                  "ajustes": [{"rubro_id": rubro.id, "nuevo_valor": 190000}]},
        )
        r = client.get(f"/cierre/{cliente.id}/historial", headers=asesor_headers)
        assert r.status_code == 200
        hist = r.json()
        assert len(hist) == 1
        assert hist[0]["anio"] == 2025
        assert hist[0]["mes"] == 3
        assert hist[0]["estado"] == "SUPERAVIT"
        assert hist[0]["n_ajustes"] == 1
        # El análisis ahora reporta cerrado_en
        r2 = client.get(f"/cierre/{cliente.id}?anio=2025&mes=3", headers=asesor_headers)
        assert r2.json()["cerrado_en"] is not None

    def test_recerrar_reemplaza_no_duplica(self, client, db, cliente, asesor_headers):
        _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {3: (200000, 180000)}},
        })
        for _ in range(2):
            client.post(
                f"/cierre/{cliente.id}/aplicar",
                headers=asesor_headers,
                json={"anio": 2025, "mes": 3, "ajustes": []},
            )
        r = client.get(f"/cierre/{cliente.id}/historial", headers=asesor_headers)
        assert len(r.json()) == 1

    def test_rollover_diciembre_crea_presupuesto_siguiente(self, client, db, cliente, asesor_headers):
        """Cerrar diciembre sin presupuesto del año siguiente lo crea clonando
        la estructura y aplica el ajuste en enero."""
        pres = _crear_presupuesto(db, cliente.id, 2025, {
            NombreCategoria.VIVIENDA: {"Alquiler": {12: (200000, 210000)}},
            NombreCategoria.SERVICIOS: {"Internet": {12: (30000, 30000)}},
        })
        rubro = pres.categorias[0].rubros[0]
        r = client.post(
            f"/cierre/{cliente.id}/aplicar",
            headers=asesor_headers,
            json={"anio": 2025, "mes": 12,
                  "ajustes": [{"rubro_id": rubro.id, "nuevo_valor": 215000}]},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["presupuesto_creado"] is True
        assert (data["anio_destino"], data["mes_destino"]) == (2026, 1)

        pres_2026 = db.query(Presupuesto).filter(
            Presupuesto.cliente_id == cliente.id, Presupuesto.anio == 2026
        ).first()
        assert pres_2026 is not None
        # Clonó las 2 categorías con sus rubros
        assert len(pres_2026.categorias) == 2
        # Y aplicó el valor en enero del rubro equivalente
        alquiler_2026 = pres_2026.categorias[0].rubros[0]
        assert alquiler_2026.nombre == "Alquiler"
        valor = db.query(ValorMensual).filter(
            ValorMensual.rubro_id == alquiler_2026.id, ValorMensual.mes == 1
        ).first()
        assert valor is not None and float(valor.presupuestado) == 215000
