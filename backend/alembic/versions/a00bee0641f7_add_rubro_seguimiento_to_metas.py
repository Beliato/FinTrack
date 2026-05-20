"""add_rubro_seguimiento_to_metas

Revision ID: a00bee0641f7
Revises: 4ca8335a4c5a
Create Date: 2026-05-19 20:08:30.849067

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a00bee0641f7'
down_revision: Union[str, None] = '4ca8335a4c5a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    tipo_seguimiento_enum = sa.Enum('AHORRO', 'CREDITO', name='tiposeguimiento')
    tipo_seguimiento_enum.create(op.get_bind(), checkfirst=True)

    op.add_column('metas', sa.Column('rubro_id', sa.Integer(), nullable=True))
    op.add_column('metas', sa.Column(
        'tipo_seguimiento',
        sa.Enum('AHORRO', 'CREDITO', name='tiposeguimiento', create_type=False),
        nullable=False,
        server_default='AHORRO',
    ))
    op.create_foreign_key(None, 'metas', 'rubros_presupuesto', ['rubro_id'], ['id'])


def downgrade() -> None:
    op.drop_constraint(None, 'metas', type_='foreignkey')
    op.drop_column('metas', 'tipo_seguimiento')
    op.drop_column('metas', 'rubro_id')
    sa.Enum(name='tiposeguimiento').drop(op.get_bind(), checkfirst=True)
