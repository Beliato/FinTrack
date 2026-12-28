"""categorías personalizadas (nombre libre + tipo)

Revision ID: f6a7b8c9d0e1
Revises: e5f6a7b8c9d0
Create Date: 2026-12-28

Convierte categorias_presupuesto.nombre de enum fijo a texto libre y agrega
`tipo` (INGRESO / AHORRO / GASTO) para clasificar el cálculo del saldo, ahora
que el nombre ya no indica la clasificación.

- nombre: enum nombrecategoria → varchar(100) (conserva los valores actuales).
- tipo: nuevo enum tipocategoria, backfill desde el nombre:
  INGRESOS → INGRESO, AHORROS_PROVISIONES → AHORRO, resto → GASTO.
El tipo enum `nombrecategoria` de Postgres se deja en su lugar (sin usar) para
no romper un downgrade; no estorba.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'f6a7b8c9d0e1'
down_revision: Union[str, None] = 'e5f6a7b8c9d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # nombre: enum → varchar(100), conservando los valores como texto.
    op.execute(
        "ALTER TABLE categorias_presupuesto "
        "ALTER COLUMN nombre TYPE varchar(100) USING nombre::text"
    )

    # tipo: crear el enum de forma idempotente y agregar la columna.
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE tipocategoria AS ENUM ('INGRESO','AHORRO','GASTO'); "
        "EXCEPTION WHEN duplicate_object THEN null; END $$;"
    )
    op.add_column(
        'categorias_presupuesto',
        sa.Column(
            'tipo',
            sa.Enum('INGRESO', 'AHORRO', 'GASTO', name='tipocategoria', create_type=False),
            nullable=False,
            server_default='GASTO',
        ),
    )

    # Backfill del tipo según el nombre de fábrica.
    op.execute("UPDATE categorias_presupuesto SET tipo = 'INGRESO' WHERE nombre = 'INGRESOS'")
    op.execute("UPDATE categorias_presupuesto SET tipo = 'AHORRO' WHERE nombre = 'AHORROS_PROVISIONES'")


def downgrade() -> None:
    op.drop_column('categorias_presupuesto', 'tipo')
    op.execute("DROP TYPE IF EXISTS tipocategoria")
    # Volver nombre a enum (mejor esfuerzo: falla si hay categorías personalizadas
    # cuyos nombres no son valores del enum original).
    op.execute(
        "ALTER TABLE categorias_presupuesto "
        "ALTER COLUMN nombre TYPE nombrecategoria USING nombre::nombrecategoria"
    )
