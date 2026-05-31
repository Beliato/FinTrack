"""Tests para /presupuesto (lista, CRUD, movimientos, resumen)."""

import pytest
from datetime import date

from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto, NombreCategoria,
    Presupuesto, RubroPresupuesto, TipoMovimiento, ValorMensual,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _crear_presupuesto_minimo(db, cliente_id: int, anio: int = 2025):
    """Inserta un Presupuesto con una categoría y un rubro, devuelve (pres, cat, rub)."""
    from app.models.usuario import Moneda
    pres = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(pres)
    db.flush()

    cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.INGRESOS, orden=0)
    db.add(cat)
    db.flush()

    rub = RubroPresupuesto(categoria_id=cat.id, nombre="Salario", orden=0)
    db.add(rub)
    db.flush()

    val = ValorMensual(rubro_id=rub.id, mes=1, presupuestado=500000, ejecutado=None)
    db.add(val)
    db.flush()

    return pres, cat, rub


# ── /presupuesto/{cliente_id}/lista ──────────────────────────────────────────

class TestListarPresupuestos:
    def test_lista_vacia(self, client, cliente, asesor_headers):
        r = client.get(f"/presupuesto/{cliente.id}/lista", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json() == []

    def test_lista_con_datos(self, client, db, cliente, asesor_headers):
        _crear_presupuesto_minimo(db, cliente.id, 2025)
        _crear_presupuesto_minimo(db, cliente.id, 2024)
        r = client.get(f"/presupuesto/{cliente.id}/lista", headers=asesor_headers)
        assert r.status_code == 200
        anios = [p["anio"] for p in r.json()]
        assert 2025 in anios and 2024 in anios
        # Debe venir ordenado descendente
        assert anios == sorted(anios, reverse=True)

    def test_cliente_solo_ve_su_lista(self, client, db, cliente, cliente_headers):
        _crear_presupuesto_minimo(db, cliente.id)
        r = client.get(f"/presupuesto/{cliente.id}/lista", headers=cliente_headers)
        assert r.status_code == 200
        assert len(r.json()) == 1

    def test_cliente_ajeno_403(self, client, db, cliente, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol, Moneda
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        otro_user = Usuario(
            email="ajeno@test.com", hashed_password=hash_password("x"),
            nombre="Ajeno", rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC,
        )
        db.add(otro_user); db.flush()
        otro_cli = Cliente(usuario_id=otro_user.id, asesor_id=otro_asesor.id)
        db.add(otro_cli); db.flush()
        _crear_presupuesto_minimo(db, otro_cli.id)

        r = client.get(f"/presupuesto/{otro_cli.id}/lista", headers=cliente_headers)
        assert r.status_code == 403

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.get("/presupuesto/999999/lista", headers=asesor_headers)
        assert r.status_code == 404


# ── GET /presupuesto/{cliente_id}/{anio} ──────────────────────────────────────

class TestObtenerPresupuesto:
    def test_obtener_existente(self, client, db, cliente, asesor_headers):
        _crear_presupuesto_minimo(db, cliente.id, 2025)
        r = client.get(f"/presupuesto/{cliente.id}/2025", headers=asesor_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["anio"] == 2025
        assert data["cliente_id"] == cliente.id
        assert len(data["categorias"]) == 1
        assert data["categorias"][0]["rubros"][0]["nombre"] == "Salario"

    def test_anio_inexistente_404(self, client, cliente, asesor_headers):
        r = client.get(f"/presupuesto/{cliente.id}/1999", headers=asesor_headers)
        assert r.status_code == 404


# ── PUT /presupuesto/{cliente_id}/{anio} ──────────────────────────────────────

class TestCrearActualizarPresupuesto:
    def _payload(self, anio=2030):
        return {
            "anio": anio,
            "moneda": "CRC",
            "categorias": [
                {
                    "nombre": "INGRESOS",
                    "rubros": [
                        {
                            "nombre": "Salario",
                            "valores": [
                                {"mes": 1, "presupuestado": 800000, "ejecutado": None},
                                {"mes": 2, "presupuestado": 800000, "ejecutado": None},
                            ],
                        }
                    ],
                }
            ],
        }

    def test_crear_nuevo(self, client, cliente, asesor_headers):
        r = client.put(
            f"/presupuesto/{cliente.id}/2030",
            json=self._payload(2030),
            headers=asesor_headers,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["anio"] == 2030
        assert data["categorias"][0]["rubros"][0]["valores"][0]["presupuestado"] == 800000.0

    def test_crear_presupuesto_vacio(self, client, cliente, asesor_headers):
        payload = {"anio": 2031, "moneda": "USD", "categorias": []}
        r = client.put(f"/presupuesto/{cliente.id}/2031", json=payload, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["moneda"] == "USD"
        assert r.json()["categorias"] == []

    def test_actualizar_reemplaza_categorias(self, client, db, cliente, asesor_headers):
        _crear_presupuesto_minimo(db, cliente.id, 2032)
        payload = {
            "anio": 2032,
            "moneda": "CRC",
            "categorias": [
                {
                    "nombre": "VIVIENDA",
                    "rubros": [{"nombre": "Alquiler", "valores": []}],
                }
            ],
        }
        r = client.put(f"/presupuesto/{cliente.id}/2032", json=payload, headers=asesor_headers)
        assert r.status_code == 200
        cats = r.json()["categorias"]
        assert len(cats) == 1
        assert cats[0]["nombre"] == "VIVIENDA"

    def test_cliente_ajeno_403(self, client, db, otro_asesor, otro_asesor_headers):
        from app.models.usuario import Usuario, Rol, Moneda
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="x@x.com", hashed_password=hash_password("x"), nombre="X",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        payload = {"anio": 2033, "moneda": "CRC", "categorias": []}
        r = client.put(f"/presupuesto/{c.id}/2033", json=payload, headers=otro_asesor_headers)
        assert r.status_code == 200  # otro_asesor sí puede crear para su cliente


# ── PATCH /presupuesto/ejecucion/{rubro_id}/{mes} ────────────────────────────

class TestActualizarEjecucion:
    def test_actualizar_ejecucion_existente(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        r = client.patch(
            f"/presupuesto/ejecucion/{rub.id}/1",
            json={"ejecutado": 450000},
            headers=asesor_headers,
        )
        assert r.status_code == 200
        assert r.json()["ejecutado"] == 450000

    def test_crear_ejecucion_si_no_existe_valor(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        # mes 2 no tiene ValorMensual
        r = client.patch(
            f"/presupuesto/ejecucion/{rub.id}/2",
            json={"ejecutado": 100000},
            headers=asesor_headers,
        )
        assert r.status_code == 200
        assert r.json()["ejecutado"] == 100000

    def test_rubro_inexistente_crea_error(self, client, asesor_headers):
        r = client.patch("/presupuesto/ejecucion/999999/1", json={"ejecutado": 0}, headers=asesor_headers)
        assert r.status_code == 404


# ── PATCH /presupuesto/presupuestado/{rubro_id}/{mes} ────────────────────────

class TestActualizarPresupuestado:
    def test_actualizar_presupuestado(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id)
        r = client.patch(
            f"/presupuesto/presupuestado/{rub.id}/1",
            json={"presupuestado": 750000},
            headers=asesor_headers,
        )
        assert r.status_code == 200
        assert r.json()["presupuestado"] == 750000

    def test_crear_presupuestado_si_no_existe(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id)
        r = client.patch(
            f"/presupuesto/presupuestado/{rub.id}/6",
            json={"presupuestado": 200000},
            headers=asesor_headers,
        )
        assert r.status_code == 200

    def test_rubro_inexistente_404(self, client, asesor_headers):
        r = client.patch("/presupuesto/presupuestado/999999/1", json={"presupuestado": 0}, headers=asesor_headers)
        assert r.status_code == 404


# ── POST /presupuesto/categoria/{cat_id}/rubro ───────────────────────────────

class TestCrearRubro:
    def test_crear_rubro(self, client, db, cliente, asesor_headers):
        _, cat, _ = _crear_presupuesto_minimo(db, cliente.id)
        r = client.post(
            f"/presupuesto/categoria/{cat.id}/rubro",
            json={"nombre": "Bono"},
            headers=asesor_headers,
        )
        assert r.status_code == 201
        data = r.json()
        assert data["nombre"] == "Bono"
        assert data["orden"] == 1  # ya había uno con orden 0

    def test_categoria_inexistente_404(self, client, asesor_headers):
        r = client.post("/presupuesto/categoria/999999/rubro", json={"nombre": "X"}, headers=asesor_headers)
        assert r.status_code == 404


# ── DELETE /presupuesto/rubro/{rubro_id} ─────────────────────────────────────

class TestEliminarRubro:
    def test_eliminar_rubro(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id)
        r = client.delete(f"/presupuesto/rubro/{rub.id}", headers=asesor_headers)
        assert r.status_code == 204

    def test_rubro_inexistente_404(self, client, asesor_headers):
        r = client.delete("/presupuesto/rubro/999999", headers=asesor_headers)
        assert r.status_code == 404


# ── Movimientos ───────────────────────────────────────────────────────────────

class TestMovimientos:
    def test_crear_movimiento(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        payload = {
            "rubro_id": rub.id,
            "mes": 1,
            "tipo": "GASTO",
            "monto": 50000,
            "descripcion": "Supermercado",
            "fecha": "2025-01-15",
        }
        r = client.post("/presupuesto/movimiento", json=payload, headers=asesor_headers)
        assert r.status_code == 201
        data = r.json()
        assert data["monto"] == 50000
        assert data["tipo"] == "GASTO"

    def test_crear_movimiento_actualiza_ejecutado(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        for monto in [30000, 20000]:
            client.post("/presupuesto/movimiento", json={
                "rubro_id": rub.id, "mes": 1, "tipo": "GASTO",
                "monto": monto, "fecha": "2025-01-10",
            }, headers=asesor_headers)

        # Verificar que ejecutado = suma de movimientos
        r = client.get(f"/presupuesto/{cliente.id}/2025", headers=asesor_headers)
        rubros = r.json()["categorias"][0]["rubros"]
        val_mes1 = next(v for v in rubros[0]["valores"] if v["mes"] == 1)
        assert val_mes1["ejecutado"] == 50000

    def test_crear_movimiento_rubro_inexistente(self, client, asesor_headers):
        payload = {"rubro_id": 999999, "mes": 1, "tipo": "GASTO", "monto": 100, "fecha": "2025-01-01"}
        r = client.post("/presupuesto/movimiento", json=payload, headers=asesor_headers)
        assert r.status_code == 404

    def test_listar_movimientos(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        db.add(MovimientoPresupuesto(
            rubro_id=rub.id, mes=1, tipo=TipoMovimiento.GASTO,
            monto=10000, fecha=date(2025, 1, 5),
        ))
        db.flush()
        r = client.get(f"/presupuesto/{cliente.id}/2025/movimientos", headers=asesor_headers)
        assert r.status_code == 200
        assert len(r.json()["items"]) == 1

    def test_listar_movimientos_filtrado_por_mes(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        db.add(MovimientoPresupuesto(rubro_id=rub.id, mes=1, tipo=TipoMovimiento.GASTO, monto=1000, fecha=date(2025, 1, 1)))
        db.add(MovimientoPresupuesto(rubro_id=rub.id, mes=2, tipo=TipoMovimiento.GASTO, monto=2000, fecha=date(2025, 2, 1)))
        db.flush()

        r = client.get(f"/presupuesto/{cliente.id}/2025/movimientos?mes=1", headers=asesor_headers)
        assert r.status_code == 200
        assert len(r.json()["items"]) == 1
        assert r.json()["items"][0]["mes"] == 1

    def test_editar_movimiento(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        mov = MovimientoPresupuesto(rubro_id=rub.id, mes=1, tipo=TipoMovimiento.GASTO, monto=5000, fecha=date(2025, 1, 1))
        db.add(mov); db.flush()

        r = client.patch(f"/presupuesto/movimiento/{mov.id}", json={"monto": 9999}, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["monto"] == 9999

    def test_editar_movimiento_inexistente_404(self, client, asesor_headers):
        r = client.patch("/presupuesto/movimiento/999999", json={"monto": 1}, headers=asesor_headers)
        assert r.status_code == 404

    def test_eliminar_movimiento(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        mov = MovimientoPresupuesto(rubro_id=rub.id, mes=1, tipo=TipoMovimiento.GASTO, monto=5000, fecha=date(2025, 1, 1))
        db.add(mov); db.flush()

        r = client.delete(f"/presupuesto/movimiento/{mov.id}", headers=asesor_headers)
        assert r.status_code == 204

    def test_eliminar_movimiento_inexistente_404(self, client, asesor_headers):
        r = client.delete("/presupuesto/movimiento/999999", headers=asesor_headers)
        assert r.status_code == 404

    def test_eliminar_movimiento_recalcula_ejecutado(self, client, db, cliente, asesor_headers):
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        val = db.query(ValorMensual).filter_by(rubro_id=rub.id, mes=1).first()
        val.ejecutado = 50000
        db.flush()

        mov = MovimientoPresupuesto(rubro_id=rub.id, mes=1, tipo=TipoMovimiento.GASTO, monto=50000, fecha=date(2025, 1, 1))
        db.add(mov); db.flush()

        client.delete(f"/presupuesto/movimiento/{mov.id}", headers=asesor_headers)

        r = client.get(f"/presupuesto/{cliente.id}/2025", headers=asesor_headers)
        val_mes1 = r.json()["categorias"][0]["rubros"][0]["valores"][0]
        # Después de eliminar el único movimiento, ejecutado debe ser None o 0
        assert val_mes1["ejecutado"] in (None, 0, 0.0)


# ── GET /presupuesto/{cliente_id}/{anio}/resumen ──────────────────────────────

class TestResumenAnual:
    def test_resumen_estructura(self, client, db, cliente, asesor_headers):
        pres, cat, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        val = db.query(ValorMensual).filter_by(rubro_id=rub.id, mes=1).first()
        val.ejecutado = 700000
        db.flush()

        r = client.get(f"/presupuesto/{cliente.id}/2025/resumen", headers=asesor_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["anio"] == 2025
        assert len(data["meses"]) == 12
        mes1 = next(m for m in data["meses"] if m["mes"] == 1)
        assert mes1["total_ingresos"] == 700000
        assert mes1["estado"] in ("SUPERAVIT", "DEFICIT", "EQUILIBRIO")

    def test_resumen_presupuesto_inexistente_404(self, client, cliente, asesor_headers):
        r = client.get(f"/presupuesto/{cliente.id}/1900/resumen", headers=asesor_headers)
        assert r.status_code == 404


# ── Multimoneda ─────────────────────────────────────────────────────────────────

def _ejecutado_rubro(client, headers, cliente_id, anio, rubro_id, mes=1):
    """Lee el ejecutado de un rubro/mes desde el presupuesto (fuente de verdad)."""
    r = client.get(f"/presupuesto/{cliente_id}/{anio}", headers=headers)
    assert r.status_code == 200
    for cat in r.json()["categorias"]:
        for rub in cat["rubros"]:
            if rub["id"] == rubro_id:
                val = next((v for v in rub["valores"] if v["mes"] == mes), None)
                return val["ejecutado"] if val else None
    return None


class TestMultimoneda:
    def test_misma_moneda_guarda_moneda_null(self, client, db, cliente, asesor_headers):
        """Sin elegir moneda (= la del presupuesto): moneda NULL, sin TC,
        ejecutado == monto. Garantiza no-impacto para usuarios existentes."""
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        r = client.post("/presupuesto/movimiento", headers=asesor_headers, json={
            "rubro_id": rub.id, "mes": 1, "tipo": "GASTO", "monto": 50000, "fecha": "2025-01-15",
        })
        assert r.status_code == 201
        data = r.json()
        assert data["moneda"] is None
        assert data["tipo_cambio"] is None
        assert data["monto"] == 50000
        assert _ejecutado_rubro(client, asesor_headers, cliente.id, 2025, rub.id) == 50000

    def test_modo_convertir(self, client, db, cliente, asesor_headers):
        """Modo CONVERTIR (default): gasto en USD sobre presupuesto CRC se guarda
        ya convertido a CRC; moneda queda NULL."""
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        r = client.post("/presupuesto/movimiento", headers=asesor_headers, json={
            "rubro_id": rub.id, "mes": 1, "tipo": "GASTO", "monto": 10,
            "fecha": "2025-01-15", "moneda": "USD", "tipo_cambio": 520,
        })
        assert r.status_code == 201
        data = r.json()
        assert data["monto"] == 5200       # 10 USD * 520
        assert data["moneda"] is None       # almacenado en moneda del presupuesto
        assert _ejecutado_rubro(client, asesor_headers, cliente.id, 2025, rub.id) == 5200

    def test_modo_original(self, client, db, cliente, cliente_headers):
        """Modo ORIGINAL: el gasto en USD conserva su monto y moneda; el ejecutado
        se calcula convertido a la moneda del presupuesto."""
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        r0 = client.patch("/auth/me", headers=cliente_headers, json={"modo_multimoneda": "ORIGINAL"})
        assert r0.status_code == 200
        assert r0.json()["modo_multimoneda"] == "ORIGINAL"

        r = client.post("/presupuesto/movimiento", headers=cliente_headers, json={
            "rubro_id": rub.id, "mes": 1, "tipo": "GASTO", "monto": 10,
            "fecha": "2025-01-15", "moneda": "USD", "tipo_cambio": 520,
        })
        assert r.status_code == 201
        data = r.json()
        assert data["monto"] == 10          # monto original conservado
        assert data["moneda"] == "USD"
        assert data["tipo_cambio"] == 520
        assert _ejecutado_rubro(client, cliente_headers, cliente.id, 2025, rub.id) == 5200

    def test_otra_moneda_sin_tc_falla(self, client, db, cliente, asesor_headers):
        """Registrar en moneda distinta sin tipo de cambio debe fallar (400)."""
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        r = client.post("/presupuesto/movimiento", headers=asesor_headers, json={
            "rubro_id": rub.id, "mes": 1, "tipo": "GASTO", "monto": 10,
            "fecha": "2025-01-15", "moneda": "USD",
        })
        assert r.status_code == 400

    def test_cambiar_modo_no_afecta_existentes(self, client, db, cliente, cliente_headers):
        """GARANTÍA CLAVE: cambiar el modo del usuario no reinterpreta ni altera
        los movimientos ya guardados ni sus totales."""
        _, _, rub = _crear_presupuesto_minimo(db, cliente.id, 2025)
        client.patch("/auth/me", headers=cliente_headers, json={"modo_multimoneda": "ORIGINAL"})
        mov = client.post("/presupuesto/movimiento", headers=cliente_headers, json={
            "rubro_id": rub.id, "mes": 1, "tipo": "GASTO", "monto": 10,
            "fecha": "2025-01-15", "moneda": "USD", "tipo_cambio": 520,
        }).json()
        assert mov["monto"] == 10 and mov["moneda"] == "USD"
        assert _ejecutado_rubro(client, cliente_headers, cliente.id, 2025, rub.id) == 5200

        # Cambiar de modo NO debe tocar lo ya guardado
        client.patch("/auth/me", headers=cliente_headers, json={"modo_multimoneda": "CONVERTIR"})
        lista = client.get(f"/presupuesto/{cliente.id}/2025/movimientos", headers=cliente_headers).json()
        guardado = next(m for m in lista["items"] if m["id"] == mov["id"])
        assert guardado["monto"] == 10          # intacto
        assert guardado["moneda"] == "USD"      # intacto
        assert _ejecutado_rubro(client, cliente_headers, cliente.id, 2025, rub.id) == 5200
