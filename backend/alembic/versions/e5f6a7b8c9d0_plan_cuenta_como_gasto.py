"""cuenta_como_gasto en planes_transferencia

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-06-12

Distingue las transferencias que son un pago real (su monto real alimenta el
ejecutado del presupuesto) de las que son solo mover dinero entre cuentas para
tenerlo disponible (no son gasto).

Agrega `cuenta_como_gasto` (bool, default true) y hace un backfill inteligente:
los ruteos cuyo destino es una cuenta propia (planilla/corriente) o de ahorro
se marcan como NO gasto; el resto (pago directo, tarjeta, efectivo) sí.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'e5f6a7b8c9d0'
down_revision: Union[str, None] = 'd4e5f6a7b8c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'planes_transferencia',
        sa.Column('cuenta_como_gasto', sa.Boolean(), nullable=False, server_default='true'),
    )
    # Backfill: destino cuenta propia o ahorro → es solo movimiento de dinero.
    op.execute(
        "UPDATE planes_transferencia AS p "
        "SET cuenta_como_gasto = false "
        "FROM cuentas_financieras AS c "
        "WHERE p.cuenta_destino_id = c.id "
        "AND c.tipo IN ('PLANILLA', 'CORRIENTE', 'AHORRO')"
    )


def downgrade() -> None:
    op.drop_column('planes_transferencia', 'cuenta_como_gasto')
