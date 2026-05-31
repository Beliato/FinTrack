"""multimoneda en movimientos + modo_multimoneda en usuarios

Revision ID: e7f4a5b8c0d1
Revises: d6e3f4a7b8c9
Create Date: 2026-05-30

Diseño orientado a NO impactar datos existentes:
- `movimientos_presupuesto.moneda` y `.tipo_cambio` se agregan NULLABLES.
  Los movimientos previos quedan en NULL, lo que se interpreta como
  "moneda del presupuesto" (factor de conversión 1) → totales idénticos.
- `usuarios.modo_multimoneda` se agrega con server_default 'CONVERTIR', así
  las filas existentes obtienen el valor sin un UPDATE explícito.
No se reescribe ni una sola fila de montos.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'e7f4a5b8c0d1'
down_revision: Union[str, None] = 'd6e3f4a7b8c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Reutiliza el tipo enum 'moneda' ya existente en Postgres (create_type=False)
    moneda_enum = sa.Enum('CRC', 'USD', name='moneda', create_type=False)

    op.add_column(
        'movimientos_presupuesto',
        sa.Column('moneda', moneda_enum, nullable=True),
    )
    op.add_column(
        'movimientos_presupuesto',
        sa.Column('tipo_cambio', sa.Numeric(precision=12, scale=4), nullable=True),
    )
    op.add_column(
        'usuarios',
        sa.Column(
            'modo_multimoneda',
            sa.String(length=20),
            nullable=False,
            server_default='CONVERTIR',
        ),
    )


def downgrade() -> None:
    op.drop_column('usuarios', 'modo_multimoneda')
    op.drop_column('movimientos_presupuesto', 'tipo_cambio')
    op.drop_column('movimientos_presupuesto', 'moneda')
