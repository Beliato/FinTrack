"""Tests para /prestamos."""

import pytest

from app.models.prestamo import Prestamo
from app.models.usuario import Moneda


# ── Helpers ───────────────────────────────────────────────────────────────────

def _crear_prestamo(db, cliente_id: int, nombre="Crédito Test"):
    p = Prestamo(
        cliente_id=cliente_id,
        nombre=nombre,
        saldo_actual=5000000,
        tasa_interes=12.5,
        cuotas_pagadas=3,
        cuotas_totales=48,
        cuota_mensual=120000,
        moneda=Moneda.CRC,
    )
    db.add(p)
    db.flush()
    return p


# ── GET /prestamos/{cliente_id} ───────────────────────────────────────────────

class TestListarPrestamos:
    def test_lista_vacia(self, client, cliente, asesor_headers):
        r = client.get(f"/prestamos/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json() == []

    def test_lista_con_prestamos(self, client, db, cliente, asesor_headers):
        _crear_prestamo(db, cliente.id, "Hipoteca")
        _crear_prestamo(db, cliente.id, "Auto")
        r = client.get(f"/prestamos/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_cliente_ve_sus_prestamos(self, client, db, cliente, cliente_headers):
        _crear_prestamo(db, cliente.id)
        r = client.get(f"/prestamos/{cliente.id}", headers=cliente_headers)
        assert r.status_code == 200
        assert len(r.json()) == 1

    def test_cliente_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="d@d.com", hashed_password=hash_password("x"), nombre="D",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        r = client.get(f"/prestamos/{c.id}", headers=cliente_headers)
        assert r.status_code == 403

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.get("/prestamos/999999", headers=asesor_headers)
        assert r.status_code == 404


# ── POST /prestamos/{cliente_id} ──────────────────────────────────────────────

class TestCrearPrestamo:
    def _payload(self):
        return {
            "nombre": "Préstamo Personal",
            "saldo_actual": 2000000,
            "tasa_interes": 18.0,
            "cuotas_pagadas": 1,
            "cuotas_totales": 24,
            "cuota_mensual": 95000,
            "moneda": "CRC",
        }

    def test_crear_prestamo(self, client, cliente, asesor_headers):
        r = client.post(f"/prestamos/{cliente.id}", json=self._payload(), headers=asesor_headers)
        assert r.status_code == 201
        data = r.json()
        assert data["nombre"] == "Préstamo Personal"
        assert data["moneda"] == "CRC"
        assert data["id"] is not None

    def test_crear_prestamo_campos_opcionales_none(self, client, cliente, asesor_headers):
        payload = {"nombre": "Rápido", "saldo_actual": 500000, "moneda": "USD",
                   "tasa_interes": None, "cuotas_pagadas": None,
                   "cuotas_totales": None, "cuota_mensual": None}
        r = client.post(f"/prestamos/{cliente.id}", json=payload, headers=asesor_headers)
        assert r.status_code == 201

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.post("/prestamos/999999", json=self._payload(), headers=asesor_headers)
        assert r.status_code == 404


# ── PUT /prestamos/{prestamo_id} ──────────────────────────────────────────────

class TestActualizarPrestamo:
    def test_actualizar_saldo(self, client, db, cliente, asesor_headers):
        p = _crear_prestamo(db, cliente.id)
        r = client.put(
            f"/prestamos/{p.id}",
            json={"saldo_actual": 4800000, "cuotas_pagadas": 4},
            headers=asesor_headers,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["saldo_actual"] == 4800000
        assert data["cuotas_pagadas"] == 4

    def test_actualizar_inexistente_404(self, client, asesor_headers):
        r = client.put("/prestamos/999999", json={"saldo_actual": 0}, headers=asesor_headers)
        assert r.status_code == 404

    def test_cliente_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="e@e.com", hashed_password=hash_password("x"), nombre="E",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        p = _crear_prestamo(db, c.id, "Ajeno")
        r = client.put(f"/prestamos/{p.id}", json={"saldo_actual": 0}, headers=cliente_headers)
        assert r.status_code == 403


# ── DELETE /prestamos/{prestamo_id} ───────────────────────────────────────────

class TestEliminarPrestamo:
    def test_eliminar_prestamo(self, client, db, cliente, asesor_headers):
        p = _crear_prestamo(db, cliente.id)
        r = client.delete(f"/prestamos/{p.id}", headers=asesor_headers)
        assert r.status_code == 204

    def test_eliminar_inexistente_404(self, client, asesor_headers):
        r = client.delete("/prestamos/999999", headers=asesor_headers)
        assert r.status_code == 404

    def test_eliminar_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="f@f.com", hashed_password=hash_password("x"), nombre="F",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        p = _crear_prestamo(db, c.id)
        r = client.delete(f"/prestamos/{p.id}", headers=cliente_headers)
        assert r.status_code == 403
