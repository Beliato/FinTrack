"""recurrencia_custom_dias

Revision ID: d6e3f4a7b8c9
Revises: c5d2e3f4a6b7
Create Date: 2026-05-23

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'd6e3f4a7b8c9'
down_revision: Union[str, None] = 'c5d2e3f4a6b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'recurrencias_custom',
        sa.Column('dias', sa.Integer(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('recurrencias_custom', 'dias')
