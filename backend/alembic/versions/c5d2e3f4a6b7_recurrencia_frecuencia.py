"""recurrencia_frecuencia

Revision ID: c5d2e3f4a6b7
Revises: b3f9a1c2d4e5
Create Date: 2026-05-23

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'c5d2e3f4a6b7'
down_revision: Union[str, None] = 'b3f9a1c2d4e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Agregar columna frecuencia_recurrencia a movimientos_presupuesto
    op.add_column(
        'movimientos_presupuesto',
        sa.Column('frecuencia_recurrencia', sa.String(length=100), nullable=True),
    )

    # 2. Migrar datos: recurrente=True → frecuencia_recurrencia='MENSUAL'
    op.execute(
        "UPDATE movimientos_presupuesto SET frecuencia_recurrencia = 'MENSUAL' WHERE recurrente = true"
    )

    # 3. Eliminar columna antigua recurrente
    op.drop_column('movimientos_presupuesto', 'recurrente')

    # 4. Crear tabla recurrencias_custom
    op.create_table(
        'recurrencias_custom',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('usuario_id', sa.Integer(), nullable=False),
        sa.Column('nombre', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_recurrencias_custom_usuario', 'recurrencias_custom', ['usuario_id'])


def downgrade() -> None:
    op.drop_index('ix_recurrencias_custom_usuario', table_name='recurrencias_custom')
    op.drop_table('recurrencias_custom')

    op.add_column(
        'movimientos_presupuesto',
        sa.Column('recurrente', sa.Boolean(), nullable=False, server_default='false'),
    )
    op.execute(
        "UPDATE movimientos_presupuesto SET recurrente = true WHERE frecuencia_recurrencia IS NOT NULL"
    )
    op.drop_column('movimientos_presupuesto', 'frecuencia_recurrencia')
