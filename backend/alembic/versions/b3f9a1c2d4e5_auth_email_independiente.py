"""auth email independiente

Revision ID: b3f9a1c2d4e5
Revises: add_recurrente_movimientos
Create Date: 2026-05-22

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'b3f9a1c2d4e5'
down_revision: Union[str, None] = 'add_recurrente_movimientos'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Ampliar el enum 'rol' con INDEPENDIENTE (PostgreSQL requiere ALTER TYPE)
    op.execute("ALTER TYPE rol ADD VALUE IF NOT EXISTS 'INDEPENDIENTE'")

    # 2. Hacer asesor_id nullable en clientes
    op.alter_column('clientes', 'asesor_id', existing_type=sa.Integer(), nullable=True)

    # 3. Crear tabla reset_tokens
    op.create_table(
        'reset_tokens',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('token', sa.String(length=128), nullable=False),
        sa.Column('usuario_id', sa.Integer(), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('usado', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_reset_tokens_token', 'reset_tokens', ['token'], unique=True)


def downgrade() -> None:
    op.drop_index('ix_reset_tokens_token', table_name='reset_tokens')
    op.drop_table('reset_tokens')
    op.alter_column('clientes', 'asesor_id', existing_type=sa.Integer(), nullable=False)
    # No se puede revertir ADD VALUE en PostgreSQL de forma simple
