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


# ── Tablero multi-cliente ─────────────────────────────────────────────────────

from datetime import date, datetime

from app.models.cierre import CierreMes
from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto, NombreCategoria, Presupuesto,
    RubroPresupuesto, ValorMensual,
)
from app.models.usuario import Moneda


def _presupuesto_con_datos(db, cliente_id, anio, mes):
    pres = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(pres); db.flush()
    cat_ing = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.INGRESOS, orden=0)
    cat_viv = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.VIVIENDA, orden=1)
    db.add_all([cat_ing, cat_viv]); db.flush()
    salario = RubroPresupuesto(categoria_id=cat_ing.id, nombre="Salario", orden=0)
    alquiler = RubroPresupuesto(categoria_id=cat_viv.id, nombre="Alquiler", orden=0)
    luz = RubroPresupuesto(categoria_id=cat_viv.id, nombre="Luz", orden=1)
    db.add_all([salario, alquiler, luz]); db.flush()
    db.add_all([
        ValorMensual(rubro_id=salario.id, mes=mes, presupuestado=500000, ejecutado=500000),
        ValorMensual(rubro_id=alquiler.id, mes=mes, presupuestado=200000, ejecutado=180000),
        ValorMensual(rubro_id=luz.id, mes=mes, presupuestado=30000, ejecutado=None),
    ])
    db.flush()
    return pres, alquiler


class TestTableroClientes:
    def test_cliente_sin_presupuesto(self, client, cliente, asesor_headers):
        r = client.get("/clientes/tablero", headers=asesor_headers)
        assert r.status_code == 200
        fila = next(f for f in r.json() if f["id"] == cliente.id)
        assert fila["estado_mes"] == "SIN_PRESUPUESTO"
        assert fila["pct_ejecucion"] is None
        assert fila["ultima_actividad"] is None
        assert fila["mes_cerrado"] is False

    def test_estado_y_pct_ejecucion(self, client, db, cliente, asesor_headers):
        _presupuesto_con_datos(db, cliente.id, 2025, 3)
        r = client.get("/clientes/tablero?anio=2025&mes=3", headers=asesor_headers)
        fila = next(f for f in r.json() if f["id"] == cliente.id)
        assert fila["estado_mes"] == "SUPERAVIT"
        # 500000 - 180000 - 30000 (Luz sin ejecucion cuenta su presupuestado)
        assert fila["saldo"] == 290000
        # 2 de 3 rubros presupuestados tienen ejecucion registrada
        assert fila["pct_ejecucion"] == 66.7

    def test_mes_sin_datos(self, client, db, cliente, asesor_headers):
        _presupuesto_con_datos(db, cliente.id, 2025, 3)
        r = client.get("/clientes/tablero?anio=2025&mes=7", headers=asesor_headers)
        fila = next(f for f in r.json() if f["id"] == cliente.id)
        assert fila["estado_mes"] == "SIN_DATOS"

    def test_ultima_actividad_y_cierre(self, client, db, cliente, asesor_headers):
        _, alquiler = _presupuesto_con_datos(db, cliente.id, 2025, 3)
        db.add(MovimientoPresupuesto(
            rubro_id=alquiler.id, mes=3, monto=180000, fecha=date(2025, 3, 10),
        ))
        db.add(CierreMes(
            cliente_id=cliente.id, anio=2025, mes=3, estado="SUPERAVIT",
            saldo=0, total_ingresos=0, total_ahorros=0, total_gastos=0, ajustes=[],
        ))
        db.flush()
        r = client.get("/clientes/tablero?anio=2025&mes=3", headers=asesor_headers)
        fila = next(f for f in r.json() if f["id"] == cliente.id)
        assert fila["ultima_actividad"] is not None
        assert fila["mes_cerrado"] is True

    def test_otro_asesor_no_ve_clientes_ajenos(self, client, cliente, otro_asesor_headers):
        r = client.get("/clientes/tablero", headers=otro_asesor_headers)
        assert r.status_code == 200
        assert r.json() == []

    def test_cliente_no_puede_ver_tablero(self, client, cliente, cliente_headers):
        r = client.get("/clientes/tablero", headers=cliente_headers)
        assert r.status_code == 403
