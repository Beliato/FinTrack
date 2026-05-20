"""Tests para /metas."""

import pytest
from datetime import date

from app.models.ahorro import BolsilloAhorro, MovimientoAhorro
from app.models.meta import Meta, Plazo, TipoSeguimiento
from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto, NombreCategoria,
    Presupuesto, RubroPresupuesto, TipoMovimiento, ValorMensual,
)
from app.models.usuario import Moneda


# ── Helpers ───────────────────────────────────────────────────────────────────

def _crear_meta(db, cliente_id: int, **kwargs):
    defaults = dict(
        nombre="Meta Test",
        moneda=Moneda.CRC,
        plazo=Plazo.CORTO,
        en_progreso=True,
        tipo_seguimiento=TipoSeguimiento.AHORRO,
        valor_objetivo=1000000,
    )
    defaults.update(kwargs)
    m = Meta(cliente_id=cliente_id, **defaults)
    db.add(m)
    db.flush()
    return m


def _crear_rubro_con_presupuesto(db, cliente_id: int):
    pres = Presupuesto(cliente_id=cliente_id, anio=2025, moneda=Moneda.CRC)
    db.add(pres); db.flush()
    cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.AHORROS_PROVISIONES, orden=0)
    db.add(cat); db.flush()
    rub = RubroPresupuesto(categoria_id=cat.id, nombre="Ahorro Meta", orden=0)
    db.add(rub); db.flush()
    return rub


# ── GET /metas/{cliente_id} ───────────────────────────────────────────────────

class TestListarMetas:
    def test_lista_vacia(self, client, cliente, asesor_headers):
        r = client.get(f"/metas/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json() == []

    def test_lista_con_metas(self, client, db, cliente, asesor_headers):
        _crear_meta(db, cliente.id, nombre="Fondo Emergencia")
        _crear_meta(db, cliente.id, nombre="Viaje")
        r = client.get(f"/metas/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_cliente_ve_sus_metas(self, client, db, cliente, cliente_headers):
        _crear_meta(db, cliente.id)
        r = client.get(f"/metas/{cliente.id}", headers=cliente_headers)
        assert r.status_code == 200

    def test_cliente_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="g@g.com", hashed_password=hash_password("x"), nombre="G",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        r = client.get(f"/metas/{c.id}", headers=cliente_headers)
        assert r.status_code == 403

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.get("/metas/999999", headers=asesor_headers)
        assert r.status_code == 404


class TestListarMetasSaldoBolsillo:
    def test_meta_con_bolsillo_muestra_saldo(self, client, db, cliente, asesor_headers):
        bolsillo = BolsilloAhorro(cliente_id=cliente.id, nombre="Bolsillo Meta", moneda=Moneda.CRC)
        db.add(bolsillo); db.flush()
        db.add(MovimientoAhorro(bolsillo_id=bolsillo.id, fecha=date(2025, 1, 1), monto=300000))
        db.flush()
        _crear_meta(db, cliente.id, bolsillo_id=bolsillo.id)

        r = client.get(f"/metas/{cliente.id}", headers=asesor_headers)
        meta = r.json()[0]
        assert meta["saldo_bolsillo"] == 300000

    def test_meta_con_rubro_muestra_acumulado(self, client, db, cliente, asesor_headers):
        rub = _crear_rubro_con_presupuesto(db, cliente.id)
        db.add(MovimientoPresupuesto(
            rubro_id=rub.id, mes=1, tipo=TipoMovimiento.GASTO,
            monto=150000, fecha=date(2025, 1, 5),
        ))
        db.flush()
        _crear_meta(db, cliente.id, rubro_id=rub.id, tipo_seguimiento=TipoSeguimiento.CREDITO)

        r = client.get(f"/metas/{cliente.id}", headers=asesor_headers)
        meta = r.json()[0]
        assert meta["acumulado_rubro"] == 150000
        assert meta["rubro_nombre"] == "Ahorro Meta"


# ── POST /metas/{cliente_id} ──────────────────────────────────────────────────

class TestCrearMeta:
    def _payload(self, **kwargs):
        base = {
            "nombre": "Fondo Retiro",
            "anio_objetivo": 2030,
            "valor_objetivo": 10000000,
            "moneda": "CRC",
            "plazo": "LARGO",
            "en_progreso": False,
            "tipo_seguimiento": "AHORRO",
            "descripcion": "Para la jubilación",
        }
        base.update(kwargs)
        return base

    def test_crear_meta_simple(self, client, cliente, asesor_headers):
        r = client.post(f"/metas/{cliente.id}", json=self._payload(), headers=asesor_headers)
        assert r.status_code == 201
        data = r.json()
        assert data["nombre"] == "Fondo Retiro"
        assert data["plazo"] == "LARGO"
        assert data["cliente_id"] == cliente.id

    def test_crear_meta_con_bolsillo(self, client, db, cliente, asesor_headers):
        b = BolsilloAhorro(cliente_id=cliente.id, nombre="B", moneda=Moneda.CRC)
        db.add(b); db.flush()
        r = client.post(
            f"/metas/{cliente.id}",
            json=self._payload(bolsillo_id=b.id),
            headers=asesor_headers,
        )
        assert r.status_code == 201
        assert r.json()["bolsillo_id"] == b.id

    def test_crear_meta_tipo_credito(self, client, db, cliente, asesor_headers):
        rub = _crear_rubro_con_presupuesto(db, cliente.id)
        r = client.post(
            f"/metas/{cliente.id}",
            json=self._payload(rubro_id=rub.id, tipo_seguimiento="CREDITO"),
            headers=asesor_headers,
        )
        assert r.status_code == 201
        assert r.json()["tipo_seguimiento"] == "CREDITO"

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.post("/metas/999999", json=self._payload(), headers=asesor_headers)
        assert r.status_code == 404


# ── PUT /metas/{meta_id} ──────────────────────────────────────────────────────

class TestActualizarMeta:
    def test_actualizar_nombre(self, client, db, cliente, asesor_headers):
        m = _crear_meta(db, cliente.id, nombre="Original")
        r = client.put(f"/metas/{m.id}", json={"nombre": "Actualizado"}, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["nombre"] == "Actualizado"

    def test_marcar_en_progreso(self, client, db, cliente, asesor_headers):
        m = _crear_meta(db, cliente.id, en_progreso=False)
        r = client.put(f"/metas/{m.id}", json={"en_progreso": True}, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["en_progreso"] is True

    def test_vincular_rubro(self, client, db, cliente, asesor_headers):
        m = _crear_meta(db, cliente.id)
        rub = _crear_rubro_con_presupuesto(db, cliente.id)
        r = client.put(
            f"/metas/{m.id}",
            json={"rubro_id": rub.id, "tipo_seguimiento": "CREDITO"},
            headers=asesor_headers,
        )
        assert r.status_code == 200
        assert r.json()["rubro_id"] == rub.id

    def test_meta_inexistente_404(self, client, asesor_headers):
        r = client.put("/metas/999999", json={"nombre": "X"}, headers=asesor_headers)
        assert r.status_code == 404

    def test_meta_ajena_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="h@h.com", hashed_password=hash_password("x"), nombre="H",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        m = _crear_meta(db, c.id)
        r = client.put(f"/metas/{m.id}", json={"nombre": "Hack"}, headers=cliente_headers)
        assert r.status_code == 403


# ── DELETE /metas/{meta_id} ───────────────────────────────────────────────────

class TestEliminarMeta:
    def test_eliminar_meta(self, client, db, cliente, asesor_headers):
        m = _crear_meta(db, cliente.id)
        r = client.delete(f"/metas/{m.id}", headers=asesor_headers)
        assert r.status_code == 204

    def test_eliminar_inexistente_404(self, client, asesor_headers):
        r = client.delete("/metas/999999", headers=asesor_headers)
        assert r.status_code == 404

    def test_eliminar_ajena_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="i@i.com", hashed_password=hash_password("x"), nombre="I",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        m = _crear_meta(db, c.id)
        r = client.delete(f"/metas/{m.id}", headers=cliente_headers)
        assert r.status_code == 403
