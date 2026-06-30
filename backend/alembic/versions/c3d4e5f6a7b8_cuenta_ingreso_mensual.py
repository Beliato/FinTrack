"""ingreso_mensual en cuentas_financieras

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-06-12

Agrega `ingreso_mensual` (nullable) a cuentas_financieras para el resumen de
fondeo por cuenta origen. Solo AÑADE una columna nullable → cero impacto en
datos existentes.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'c3d4e5f6a7b8'
down_revision: Union[str, None] = 'b2c3d4e5f6a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'cuentas_financieras',
        sa.Column('ingreso_mensual', sa.Numeric(15, 2), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('cuentas_financieras', 'ingreso_mensual')
