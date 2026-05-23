"""add_recurrente_movimientos

Revision ID: add_recurrente_movimientos
Revises: a00bee0641f7
Create Date: 2026-05-22 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'add_recurrente_movimientos'
down_revision: Union[str, None] = 'a00bee0641f7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'movimientos_presupuesto',
        sa.Column('recurrente', sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column('movimientos_presupuesto', 'recurrente')
