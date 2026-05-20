"""
Fixtures compartidas para toda la suite de tests de FinTrack.

Estrategia de aislamiento:
- engine (scope=session): crea el esquema una vez por sesión de pytest.
- db (scope=function): cada test obtiene una Session ligada a una conexión
  que usa SAVEPOINT, así el rollback al final borra todos los cambios sin
  tocar las tablas permanentes.
- client (scope=function): TestClient con get_db sobreescrito a la misma db.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import Base, get_db
from app.core.security import create_access_token, hash_password
from app.models.cliente import Cliente
from app.models.usuario import Moneda, Rol, Usuario
from main import app

TEST_DB_URL = "postgresql://fintrack:fintrack123@localhost:5432/fintrack_test"


# ── Engine (una vez por sesión) ───────────────────────────────────────────────

@pytest.fixture(scope="session")
def engine():
    _engine = create_engine(TEST_DB_URL, echo=False)
    # Crear todas las tablas (enum types incluidos via los modelos)
    Base.metadata.create_all(bind=_engine)
    yield _engine
    Base.metadata.drop_all(bind=_engine)
    _engine.dispose()


# ── DB session con rollback por función ───────────────────────────────────────

@pytest.fixture(scope="function")
def db(engine):
    """
    Devuelve una Session cuya transacción se hace rollback al terminar el test.
    Usa join_transaction_mode='create_savepoint' para que db.commit() dentro
    del código de producción no rompa el rollback externo.
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(connection, join_transaction_mode="create_savepoint")

    yield session

    session.close()
    transaction.rollback()
    connection.close()


# ── TestClient con get_db sobreescrito ────────────────────────────────────────

@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


# ── Usuarios y tokens ─────────────────────────────────────────────────────────

@pytest.fixture
def asesor(db) -> Usuario:
    user = Usuario(
        email="asesor@test.com",
        hashed_password=hash_password("test1234"),
        nombre="Asesor Test",
        rol=Rol.ASESOR,
        moneda_preferida=Moneda.CRC,
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def asesor_token(asesor) -> str:
    return create_access_token(
        {"sub": str(asesor.id), "rol": asesor.rol.value, "email": asesor.email}
    )


@pytest.fixture
def asesor_headers(asesor_token) -> dict:
    return {"Authorization": f"Bearer {asesor_token}"}


@pytest.fixture
def cliente_usuario(db) -> Usuario:
    user = Usuario(
        email="cliente@test.com",
        hashed_password=hash_password("test1234"),
        nombre="Cliente Test",
        rol=Rol.CLIENTE,
        moneda_preferida=Moneda.CRC,
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def cliente(db, cliente_usuario, asesor) -> Cliente:
    c = Cliente(
        usuario_id=cliente_usuario.id,
        asesor_id=asesor.id,
        pais="CR",
        celular="88881234",
        instagram=None,
    )
    db.add(c)
    db.flush()
    return c


@pytest.fixture
def cliente_token(cliente_usuario) -> str:
    return create_access_token(
        {"sub": str(cliente_usuario.id), "rol": "CLIENTE", "email": cliente_usuario.email}
    )


@pytest.fixture
def cliente_headers(cliente_token) -> dict:
    return {"Authorization": f"Bearer {cliente_token}"}


# ── Otro asesor (para probar aislamiento entre asesores) ─────────────────────

@pytest.fixture
def otro_asesor(db) -> Usuario:
    user = Usuario(
        email="otro_asesor@test.com",
        hashed_password=hash_password("test1234"),
        nombre="Otro Asesor",
        rol=Rol.ASESOR,
        moneda_preferida=Moneda.USD,
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def otro_asesor_headers(otro_asesor) -> dict:
    token = create_access_token(
        {"sub": str(otro_asesor.id), "rol": otro_asesor.rol.value, "email": otro_asesor.email}
    )
    return {"Authorization": f"Bearer {token}"}
