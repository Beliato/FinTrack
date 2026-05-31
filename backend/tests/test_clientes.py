"""Tests para /clientes."""

import pytest


class TestListarClientes:
    def test_asesor_lista_sus_clientes(self, client, cliente, asesor_headers):
        r = client.get("/clientes", headers=asesor_headers)
        assert r.status_code == 200
        ids = [c["id"] for c in r.json()]
        assert cliente.id in ids

    def test_asesor_no_ve_clientes_de_otro_asesor(self, client, cliente, otro_asesor_headers):
        r = client.get("/clientes", headers=otro_asesor_headers)
        assert r.status_code == 200
        assert r.json() == []

    def test_cliente_no_puede_listar(self, client, cliente, cliente_headers):
        r = client.get("/clientes", headers=cliente_headers)
        assert r.status_code == 403

    def test_sin_autenticacion(self, client):
        r = client.get("/clientes")
        assert r.status_code == 403


class TestCrearCliente:
    def test_asesor_crea_cliente(self, client, asesor, asesor_headers):
        payload = {
            "email": "nuevo@test.com",
            "password": "pass123",
            "nombre": "Nuevo Cliente",
            "pais": "CR",
            "celular": "70001234",
            "instagram": "@nuevo",
        }
        r = client.post("/clientes", json=payload, headers=asesor_headers)
        assert r.status_code == 201
        data = r.json()
        assert data["id"] is not None
        assert data["pais"] == "CR"

    def test_email_duplicado_falla(self, client, asesor, cliente_usuario, asesor_headers):
        payload = {
            "email": "cliente@test.com",  # ya existe en cliente_usuario
            "password": "pass123",
            "nombre": "Dup",
            "pais": "CR",
            "celular": None,
            "instagram": None,
        }
        r = client.post("/clientes", json=payload, headers=asesor_headers)
        assert r.status_code == 400
        assert "Email ya registrado" in r.json()["detail"]

    def test_cliente_no_puede_crear_clientes(self, client, cliente, cliente_headers):
        payload = {"email": "x@x.com", "password": "x", "nombre": "X", "pais": "CR",
                   "celular": None, "instagram": None}
        r = client.post("/clientes", json=payload, headers=cliente_headers)
        assert r.status_code == 403


class TestObtenerCliente:
    def test_asesor_obtiene_cliente(self, client, cliente, asesor_headers):
        r = client.get(f"/clientes/{cliente.id}", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["id"] == cliente.id

    def test_cliente_obtiene_su_propio_perfil(self, client, cliente, cliente_headers):
        r = client.get(f"/clientes/{cliente.id}", headers=cliente_headers)
        assert r.status_code == 200

    def test_cliente_no_puede_ver_otro_cliente(self, client, db, asesor, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol, Moneda
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        otro_user = Usuario(
            email="otro@cliente.com",
            hashed_password=hash_password("x"),
            nombre="Otro",
            rol=Rol.CLIENTE,
            moneda_preferida=Moneda.CRC,
        )
        db.add(otro_user)
        db.flush()
        otro_cliente = Cliente(usuario_id=otro_user.id, asesor_id=otro_asesor.id)
        db.add(otro_cliente)
        db.flush()

        r = client.get(f"/clientes/{otro_cliente.id}", headers=cliente_headers)
        assert r.status_code == 403

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.get("/clientes/999999", headers=asesor_headers)
        assert r.status_code == 404

    def test_independiente_no_puede_ver_otro_cliente(self, client, db, asesor):
        """IDOR: un usuario INDEPENDIENTE no debe poder leer el perfil ajeno."""
        from app.models.usuario import Usuario, Rol, Moneda
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        from app.core.security import create_access_token

        indep_user = Usuario(
            email="indep@test.com", hashed_password=hash_password("x"),
            nombre="Indep", rol=Rol.INDEPENDIENTE, moneda_preferida=Moneda.CRC,
        )
        db.add(indep_user); db.flush()
        db.add(Cliente(usuario_id=indep_user.id, asesor_id=None)); db.flush()

        victima_user = Usuario(
            email="victima@test.com", hashed_password=hash_password("x"),
            nombre="Victima", rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC,
        )
        db.add(victima_user); db.flush()
        victima = Cliente(usuario_id=victima_user.id, asesor_id=asesor.id)
        db.add(victima); db.flush()

        token = create_access_token({"sub": str(indep_user.id), "rol": "INDEPENDIENTE"})
        headers = {"Authorization": f"Bearer {token}"}
        r = client.get(f"/clientes/{victima.id}", headers=headers)
        assert r.status_code == 403


class TestActualizarCliente:
    def test_actualizar_pais(self, client, cliente, asesor_headers):
        r = client.put(f"/clientes/{cliente.id}", json={"pais": "US"}, headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["pais"] == "US"

    def test_cliente_no_puede_actualizar_otro_cliente(self, client, db, asesor, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol, Moneda
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        otro_user = Usuario(
            email="otro2@cliente.com",
            hashed_password=hash_password("x"),
            nombre="Otro2",
            rol=Rol.CLIENTE,
            moneda_preferida=Moneda.CRC,
        )
        db.add(otro_user)
        db.flush()
        otro_cliente = Cliente(usuario_id=otro_user.id, asesor_id=otro_asesor.id)
        db.add(otro_cliente)
        db.flush()

        r = client.put(f"/clientes/{otro_cliente.id}", json={"pais": "US"}, headers=cliente_headers)
        assert r.status_code == 403

    def test_actualizar_inexistente_404(self, client, asesor_headers):
        r = client.put("/clientes/999999", json={"pais": "US"}, headers=asesor_headers)
        assert r.status_code == 404

    def test_independiente_no_puede_actualizar_otro_cliente(self, client, db, asesor):
        """IDOR: un usuario INDEPENDIENTE no debe poder modificar el perfil ajeno."""
        from app.models.usuario import Usuario, Rol, Moneda
        from app.models.cliente import Cliente
        from app.core.security import hash_password, create_access_token

        indep_user = Usuario(
            email="indep2@test.com", hashed_password=hash_password("x"),
            nombre="Indep2", rol=Rol.INDEPENDIENTE, moneda_preferida=Moneda.CRC,
        )
        db.add(indep_user); db.flush()
        db.add(Cliente(usuario_id=indep_user.id, asesor_id=None)); db.flush()

        victima_user = Usuario(
            email="victima2@test.com", hashed_password=hash_password("x"),
            nombre="Victima2", rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC,
        )
        db.add(victima_user); db.flush()
        victima = Cliente(usuario_id=victima_user.id, asesor_id=asesor.id, pais="CR")
        db.add(victima); db.flush()

        token = create_access_token({"sub": str(indep_user.id), "rol": "INDEPENDIENTE"})
        headers = {"Authorization": f"Bearer {token}"}
        r = client.put(f"/clientes/{victima.id}", json={"pais": "US"}, headers=headers)
        assert r.status_code == 403
