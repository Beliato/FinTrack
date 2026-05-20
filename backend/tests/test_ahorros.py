"""Tests para /ahorros (bolsillos y movimientos)."""

import pytest
from datetime import date

from app.models.ahorro import BolsilloAhorro, MovimientoAhorro
from app.models.usuario import Moneda


# ── Helpers ───────────────────────────────────────────────────────────────────

def _crear_bolsillo(db, cliente_id: int, nombre="Fondo Test", moneda=Moneda.CRC):
    b = BolsilloAhorro(cliente_id=cliente_id, nombre=nombre, moneda=moneda)
    db.add(b)
    db.flush()
    return b


def _crear_movimiento(db, bolsillo_id: int, monto: float, fecha=date(2025, 1, 10)):
    m = MovimientoAhorro(bolsillo_id=bolsillo_id, fecha=fecha, monto=monto, descripcion="Test")
    db.add(m)
    db.flush()
    return m


# ── GET /ahorros/{cliente_id} ─────────────────────────────────────────────────

class TestListarBolsillos:
    def test_lista_vacia(self, client, cliente, asesor_headers):
        r = client.get(f"/ahorros/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json() == []

    def test_lista_con_bolsillos(self, client, db, cliente, asesor_headers):
        _crear_bolsillo(db, cliente.id, "Fondo Paz")
        _crear_bolsillo(db, cliente.id, "Vacaciones", Moneda.USD)
        r = client.get(f"/ahorros/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_saldo_calculado(self, client, db, cliente, asesor_headers):
        b = _crear_bolsillo(db, cliente.id)
        _crear_movimiento(db, b.id, 100000)
        _crear_movimiento(db, b.id, -30000)
        r = client.get(f"/ahorros/{cliente.id}", headers=asesor_headers)
        saldo = r.json()[0]["saldo_actual"]
        assert saldo == 70000

    def test_cliente_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="a@a.com", hashed_password=hash_password("x"), nombre="A",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()

        r = client.get(f"/ahorros/{c.id}", headers=cliente_headers)
        assert r.status_code == 403

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.get("/ahorros/999999", headers=asesor_headers)
        assert r.status_code == 404


# ── POST /ahorros/{cliente_id} ────────────────────────────────────────────────

class TestCrearBolsillo:
    def test_crear_bolsillo_crc(self, client, cliente, asesor_headers):
        r = client.post(
            f"/ahorros/{cliente.id}",
            json={"nombre": "Emergencias", "moneda": "CRC"},
            headers=asesor_headers,
        )
        assert r.status_code == 201
        data = r.json()
        assert data["nombre"] == "Emergencias"
        assert data["saldo_actual"] == 0.0
        assert data["moneda"] == "CRC"

    def test_crear_bolsillo_usd(self, client, cliente, asesor_headers):
        r = client.post(
            f"/ahorros/{cliente.id}",
            json={"nombre": "Viaje", "moneda": "USD"},
            headers=asesor_headers,
        )
        assert r.status_code == 201
        assert r.json()["moneda"] == "USD"

    def test_cliente_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="b@b.com", hashed_password=hash_password("x"), nombre="B",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        r = client.post(f"/ahorros/{c.id}", json={"nombre": "X", "moneda": "CRC"}, headers=cliente_headers)
        assert r.status_code == 403


# ── GET /ahorros/bolsillo/{id}/movimientos ────────────────────────────────────

class TestListarMovimientosBolsillo:
    def test_lista_movimientos(self, client, db, cliente, asesor_headers):
        b = _crear_bolsillo(db, cliente.id)
        _crear_movimiento(db, b.id, 50000, date(2025, 1, 5))
        _crear_movimiento(db, b.id, -10000, date(2025, 1, 10))

        r = client.get(f"/ahorros/bolsillo/{b.id}/movimientos", headers=asesor_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["bolsillo"]["id"] == b.id
        assert len(data["movimientos"]) == 2
        assert data["total_paginas"] == 1

    def test_paginacion(self, client, db, cliente, asesor_headers):
        b = _crear_bolsillo(db, cliente.id)
        for i in range(5):
            _crear_movimiento(db, b.id, 1000 * (i + 1), date(2025, 1, i + 1))

        r = client.get(f"/ahorros/bolsillo/{b.id}/movimientos?pagina=1&por_pagina=2", headers=asesor_headers)
        assert r.status_code == 200
        data = r.json()
        assert len(data["movimientos"]) == 2
        assert data["total_paginas"] == 3

    def test_filtro_fecha_desde(self, client, db, cliente, asesor_headers):
        b = _crear_bolsillo(db, cliente.id)
        _crear_movimiento(db, b.id, 1000, date(2025, 1, 1))
        _crear_movimiento(db, b.id, 2000, date(2025, 3, 1))

        r = client.get(
            f"/ahorros/bolsillo/{b.id}/movimientos?fecha_desde=2025-02-01",
            headers=asesor_headers,
        )
        assert r.status_code == 200
        assert len(r.json()["movimientos"]) == 1

    def test_filtro_fecha_hasta(self, client, db, cliente, asesor_headers):
        b = _crear_bolsillo(db, cliente.id)
        _crear_movimiento(db, b.id, 1000, date(2025, 1, 1))
        _crear_movimiento(db, b.id, 2000, date(2025, 6, 1))

        r = client.get(
            f"/ahorros/bolsillo/{b.id}/movimientos?fecha_hasta=2025-03-31",
            headers=asesor_headers,
        )
        assert r.status_code == 200
        assert len(r.json()["movimientos"]) == 1

    def test_bolsillo_inexistente_404(self, client, asesor_headers):
        r = client.get("/ahorros/bolsillo/999999/movimientos", headers=asesor_headers)
        assert r.status_code == 404


# ── POST /ahorros/bolsillo/{id}/movimientos ───────────────────────────────────

class TestCrearMovimientoAhorro:
    def test_deposito(self, client, db, cliente, asesor_headers):
        b = _crear_bolsillo(db, cliente.id)
        r = client.post(
            f"/ahorros/bolsillo/{b.id}/movimientos",
            json={"fecha": "2025-01-15", "monto": 200000, "descripcion": "Ahorro enero"},
            headers=asesor_headers,
        )
        assert r.status_code == 201
        assert r.json()["monto"] == 200000

    def test_retiro_negativo(self, client, db, cliente, asesor_headers):
        b = _crear_bolsillo(db, cliente.id)
        r = client.post(
            f"/ahorros/bolsillo/{b.id}/movimientos",
            json={"fecha": "2025-01-20", "monto": -50000, "descripcion": "Retiro"},
            headers=asesor_headers,
        )
        assert r.status_code == 201
        assert r.json()["monto"] == -50000

    def test_bolsillo_inexistente_404(self, client, asesor_headers):
        r = client.post(
            "/ahorros/bolsillo/999999/movimientos",
            json={"fecha": "2025-01-01", "monto": 1000},
            headers=asesor_headers,
        )
        assert r.status_code == 404


# ── DELETE /ahorros/movimiento/{id} ──────────────────────────────────────────

class TestEliminarMovimientoAhorro:
    def test_eliminar_movimiento(self, client, db, cliente, asesor_headers):
        b = _crear_bolsillo(db, cliente.id)
        m = _crear_movimiento(db, b.id, 10000)
        r = client.delete(f"/ahorros/movimiento/{m.id}", headers=asesor_headers)
        assert r.status_code == 204

    def test_eliminar_inexistente_404(self, client, asesor_headers):
        r = client.delete("/ahorros/movimiento/999999", headers=asesor_headers)
        assert r.status_code == 404

    def test_cliente_no_puede_eliminar_movimiento_ajeno(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="c@c.com", hashed_password=hash_password("x"), nombre="C",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        b = _crear_bolsillo(db, c.id)
        m = _crear_movimiento(db, b.id, 5000)

        r = client.delete(f"/ahorros/movimiento/{m.id}", headers=cliente_headers)
        assert r.status_code == 403
