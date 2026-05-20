"""Tests para /auth (login, /me, /me/cliente)."""

import pytest


class TestLogin:
    def test_login_exitoso(self, client, asesor):
        r = client.post("/auth/login", json={"email": "asesor@test.com", "password": "test1234"})
        assert r.status_code == 200
        data = r.json()
        assert "access_token" in data
        assert data["usuario"]["email"] == "asesor@test.com"
        assert data["usuario"]["rol"] == "ASESOR"

    def test_login_password_incorrecto(self, client, asesor):
        r = client.post("/auth/login", json={"email": "asesor@test.com", "password": "mala"})
        assert r.status_code == 401
        assert "Credenciales" in r.json()["detail"]

    def test_login_email_inexistente(self, client):
        r = client.post("/auth/login", json={"email": "noexiste@test.com", "password": "abc"})
        assert r.status_code == 401

    def test_login_devuelve_token_type_bearer(self, client, asesor):
        r = client.post("/auth/login", json={"email": "asesor@test.com", "password": "test1234"})
        assert r.json()["token_type"] == "bearer"


class TestMe:
    def test_me_asesor(self, client, asesor, asesor_headers):
        r = client.get("/auth/me", headers=asesor_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["email"] == "asesor@test.com"
        assert data["rol"] == "ASESOR"

    def test_me_sin_token(self, client):
        r = client.get("/auth/me")
        assert r.status_code == 403  # HTTPBearer devuelve 403 si no hay token

    def test_me_token_invalido(self, client):
        r = client.get("/auth/me", headers={"Authorization": "Bearer token.falso.aqui"})
        assert r.status_code == 401

    def test_me_cliente(self, client, cliente_usuario, cliente_headers):
        r = client.get("/auth/me", headers=cliente_headers)
        assert r.status_code == 200
        assert r.json()["rol"] == "CLIENTE"


class TestMeCliente:
    def test_me_cliente_con_perfil(self, client, cliente, cliente_headers):
        r = client.get("/auth/me/cliente", headers=cliente_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == cliente.id
        assert data["nombre"] == "Cliente Test"

    def test_me_cliente_con_rol_asesor_falla(self, client, asesor, asesor_headers):
        r = client.get("/auth/me/cliente", headers=asesor_headers)
        assert r.status_code == 403

    def test_me_cliente_usuario_sin_perfil(self, client, db, cliente_usuario, cliente_headers):
        """Usuario con rol CLIENTE pero sin registro en tabla clientes."""
        # cliente_usuario existe pero sin fixture cliente, así que no hay perfil
        # Creamos un usuario CLIENTE sin perfil
        from app.models.usuario import Usuario, Rol
        from app.core.security import hash_password, create_access_token
        from app.models.usuario import Moneda
        user = Usuario(
            email="sinperfil@test.com",
            hashed_password=hash_password("x"),
            nombre="Sin Perfil",
            rol=Rol.CLIENTE,
            moneda_preferida=Moneda.CRC,
        )
        db.add(user)
        db.flush()
        token = create_access_token({"sub": str(user.id), "rol": "CLIENTE", "email": user.email})
        r = client.get("/auth/me/cliente", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 404
