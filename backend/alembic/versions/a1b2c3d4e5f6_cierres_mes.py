"""historial de cierres de mes

Revision ID: a1b2c3d4e5f6
Revises: f8a9b0c1d2e3
Create Date: 2026-06-10

Tabla nueva cierres_mes: registro histórico de cada cierre ejecutado
(resumen del mes + ajustes aplicados al mes siguiente, en JSONB para
auditoría). Un cierre por (cliente, anio, mes); re-cerrar reemplaza.
Solo CREA una tabla → cero impacto en datos existentes.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'f8a9b0c1d2e3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'cierres_mes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('cliente_id', sa.Integer(), sa.ForeignKey('clientes.id'), nullable=False),
        sa.Column('anio', sa.Integer(), nullable=False),
        sa.Column('mes', sa.Integer(), nullable=False),
        sa.Column('estado', sa.String(20), nullable=False),
        sa.Column('saldo', sa.Numeric(15, 2), nullable=False),
        sa.Column('total_ingresos', sa.Numeric(15, 2), nullable=False),
        sa.Column('total_ahorros', sa.Numeric(15, 2), nullable=False),
        sa.Column('total_gastos', sa.Numeric(15, 2), nullable=False),
        sa.Column('ajustes', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('cliente_id', 'anio', 'mes'),
    )


def downgrade() -> None:
    op.drop_table('cierres_mes')
