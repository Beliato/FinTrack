"""Tests para /diagnostico y /recomendaciones."""

import pytest

from app.models.diagnostico import Diagnostico, Recomendacion


# ── Helpers ───────────────────────────────────────────────────────────────────

def _payload_diag():
    return {
        "metodo_financiero": "Envelopes",
        "sentimiento": "Positivo",
        "ingresos_fijos": "Sí",
        "conoce_finanzas": "Básico",
        "hace_presupuesto": "Sí",
        "revisa_finanzas": "Mensual",
        "tiene_emprendimiento": "No",
        "cuentas_separadas": "No",
        "objetivo_asesoria": "Ahorro",
        "que_cambiar": "Gastos hormiga",
        "referido_por": "Instagram",
        "es_padre_madre": "No",
        "num_hijos": None,
        "responsable_finanzas": "Ambos",
    }


# ── GET /diagnostico/{cliente_id} ─────────────────────────────────────────────

class TestObtenerDiagnostico:
    def test_sin_diagnostico_devuelve_none(self, client, cliente, asesor_headers):
        r = client.get(f"/diagnostico/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json() is None

    def test_con_diagnostico(self, client, db, cliente, asesor_headers):
        diag = Diagnostico(cliente_id=cliente.id, metodo_financiero="50/30/20")
        db.add(diag); db.flush()
        r = client.get(f"/diagnostico/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["metodo_financiero"] == "50/30/20"

    def test_cliente_ve_su_diagnostico(self, client, db, cliente, cliente_headers):
        diag = Diagnostico(cliente_id=cliente.id, metodo_financiero="Kakeibo")
        db.add(diag); db.flush()
        r = client.get(f"/diagnostico/{cliente.id}", headers=cliente_headers)
        assert r.status_code == 200

    def test_cliente_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol, Moneda
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="j@j.com", hashed_password=hash_password("x"), nombre="J",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        r = client.get(f"/diagnostico/{c.id}", headers=cliente_headers)
        assert r.status_code == 403

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.get("/diagnostico/999999", headers=asesor_headers)
        assert r.status_code == 404


# ── PUT /diagnostico/{cliente_id} ─────────────────────────────────────────────

class TestGuardarDiagnostico:
    def test_crear_nuevo_diagnostico(self, client, cliente, asesor_headers):
        r = client.put(f"/diagnostico/{cliente.id}", json=_payload_diag(), headers=asesor_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["metodo_financiero"] == "Envelopes"
        assert data["cliente_id"] == cliente.id
        assert data["id"] is not None

    def test_actualizar_diagnostico_existente(self, client, db, cliente, asesor_headers):
        diag = Diagnostico(cliente_id=cliente.id, metodo_financiero="Antiguo")
        db.add(diag); db.flush()

        payload = _payload_diag()
        payload["metodo_financiero"] = "Nuevo método"
        r = client.put(f"/diagnostico/{cliente.id}", json=payload, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["metodo_financiero"] == "Nuevo método"
        # No debe crear duplicado
        r2 = client.get(f"/diagnostico/{cliente.id}", headers=asesor_headers)
        assert r2.json()["metodo_financiero"] == "Nuevo método"

    def test_campos_opcionales_none(self, client, cliente, asesor_headers):
        payload = {k: None for k in _payload_diag().keys()}
        r = client.put(f"/diagnostico/{cliente.id}", json=payload, headers=asesor_headers)
        assert r.status_code == 200

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.put("/diagnostico/999999", json=_payload_diag(), headers=asesor_headers)
        assert r.status_code == 404


# ── GET /recomendaciones/{cliente_id} ─────────────────────────────────────────

class TestListarRecomendaciones:
    def test_lista_vacia(self, client, cliente, asesor_headers):
        r = client.get(f"/recomendaciones/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json() == []

    def test_lista_con_recomendaciones(self, client, db, cliente, asesor, asesor_headers):
        db.add(Recomendacion(cliente_id=cliente.id, asesor_id=asesor.id, contenido="Rec 1"))
        db.add(Recomendacion(cliente_id=cliente.id, asesor_id=asesor.id, contenido="Rec 2"))
        db.flush()
        r = client.get(f"/recomendaciones/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_cliente_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol, Moneda
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="k@k.com", hashed_password=hash_password("x"), nombre="K",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        r = client.get(f"/recomendaciones/{c.id}", headers=cliente_headers)
        assert r.status_code == 403


# ── POST /recomendaciones/{cliente_id} ────────────────────────────────────────

class TestCrearRecomendacion:
    def test_asesor_crea_recomendacion(self, client, cliente, asesor_headers):
        r = client.post(
            f"/recomendaciones/{cliente.id}",
            json={"contenido": "Reducir gastos en entretenimiento"},
            headers=asesor_headers,
        )
        assert r.status_code == 201
        data = r.json()
        assert data["contenido"] == "Reducir gastos en entretenimiento"
        assert data["cliente_id"] == cliente.id

    def test_cliente_no_puede_crear_recomendacion(self, client, cliente, cliente_headers):
        r = client.post(
            f"/recomendaciones/{cliente.id}",
            json={"contenido": "Hack"},
            headers=cliente_headers,
        )
        assert r.status_code == 403

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.post(
            "/recomendaciones/999999",
            json={"contenido": "Test"},
            headers=asesor_headers,
        )
        assert r.status_code == 404
