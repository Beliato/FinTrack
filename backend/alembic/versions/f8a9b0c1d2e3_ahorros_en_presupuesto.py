"""ahorros en presupuesto: vincula movimientos con bolsillos

Revision ID: f8a9b0c1d2e3
Revises: e7f4a5b8c0d1
Create Date: 2026-05-30

Permite depositar a / pagar desde un bolsillo de ahorro desde el presupuesto.
Solo AGREGA columnas nullable / con default → cero impacto en datos existentes:
- movimientos_presupuesto.bolsillo_id      FK nullable a bolsillos_ahorro
- movimientos_presupuesto.cubierto_por_ahorro  bool, server_default false
- movimientos_ahorro.movimiento_presupuesto_id FK nullable (back-link 1:1)
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'f8a9b0c1d2e3'
down_revision: Union[str, None] = 'e7f4a5b8c0d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'movimientos_presupuesto',
        sa.Column('bolsillo_id', sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        'fk_movpresup_bolsillo', 'movimientos_presupuesto', 'bolsillos_ahorro',
        ['bolsillo_id'], ['id'],
    )
    op.add_column(
        'movimientos_presupuesto',
        sa.Column('cubierto_por_ahorro', sa.Boolean(), nullable=False, server_default='false'),
    )
    op.add_column(
        'movimientos_ahorro',
        sa.Column('movimiento_presupuesto_id', sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        'fk_movahorro_movpresup', 'movimientos_ahorro', 'movimientos_presupuesto',
        ['movimiento_presupuesto_id'], ['id'],
    )


def downgrade() -> None:
    op.drop_constraint('fk_movahorro_movpresup', 'movimientos_ahorro', type_='foreignkey')
    op.drop_column('movimientos_ahorro', 'movimiento_presupuesto_id')
    op.drop_constraint('fk_movpresup_bolsillo', 'movimientos_presupuesto', type_='foreignkey')
    op.drop_column('movimientos_presupuesto', 'cubierto_por_ahorro')
    op.drop_column('movimientos_presupuesto', 'bolsillo_id')
