"""plan de transferencias / pagos del mes

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-06-12

Tres tablas nuevas para la capa de ejecución sobre el presupuesto:
- cuentas_financieras: catálogo de cuentas del cliente (origen/destino).
- planes_transferencia: ruteo recurrente por rubro (origen→destino + día).
- ejecuciones_transferencia: estado mensual (efectuada + monto_real).
Solo CREA tablas → cero impacto en datos existentes.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ENUM as PGEnum

# ENUM del dialecto PG con create_type=False: NO emite CREATE TYPE (a diferencia
# del sa.Enum genérico, que lo emite igual e ignora create_type aquí). Los tipos
# se gestionan a mano: `moneda` ya existe; `tipocuenta` se crea con un DO block.
_tipocuenta = PGEnum(
    'PLANILLA', 'CORRIENTE', 'AHORRO', 'TARJETA', 'EFECTIVO', 'PAGO_DIRECTO',
    name='tipocuenta', create_type=False,
)
_moneda = PGEnum('CRC', 'USD', name='moneda', create_type=False)

revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear el enum tipocuenta de forma idempotente (PostgreSQL no soporta
    # CREATE TYPE IF NOT EXISTS). `moneda` ya existe de migraciones previas.
    # Ambas columnas usan create_type=False para no reintentar el CREATE TYPE.
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE tipocuenta AS ENUM "
        "('PLANILLA','CORRIENTE','AHORRO','TARJETA','EFECTIVO','PAGO_DIRECTO'); "
        "EXCEPTION WHEN duplicate_object THEN null; END $$;"
    )
    op.create_table(
        'cuentas_financieras',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('cliente_id', sa.Integer(), sa.ForeignKey('clientes.id'), nullable=False),
        sa.Column('nombre', sa.String(255), nullable=False),
        sa.Column('tipo', _tipocuenta, nullable=False, server_default='CORRIENTE'),
        sa.Column('moneda', _moneda, nullable=False, server_default='CRC'),
        sa.Column('activo', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        'planes_transferencia',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('rubro_id', sa.Integer(), sa.ForeignKey('rubros_presupuesto.id', ondelete='CASCADE'), nullable=False),
        sa.Column('cuenta_origen_id', sa.Integer(), sa.ForeignKey('cuentas_financieras.id'), nullable=True),
        sa.Column('cuenta_destino_id', sa.Integer(), sa.ForeignKey('cuentas_financieras.id'), nullable=True),
        sa.Column('dia_pago', sa.Integer(), nullable=True),
        sa.Column('activo', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('rubro_id'),
    )

    op.create_table(
        'ejecuciones_transferencia',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('plan_id', sa.Integer(), sa.ForeignKey('planes_transferencia.id', ondelete='CASCADE'), nullable=False),
        sa.Column('anio', sa.Integer(), nullable=False),
        sa.Column('mes', sa.Integer(), nullable=False),
        sa.Column('efectuada', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('monto_real', sa.Numeric(15, 2), nullable=True),
        sa.Column('fecha_efectuada', sa.Date(), nullable=True),
        sa.Column('movimiento_id', sa.Integer(), sa.ForeignKey('movimientos_presupuesto.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('plan_id', 'anio', 'mes'),
    )


def downgrade() -> None:
    op.drop_table('ejecuciones_transferencia')
    op.drop_table('planes_transferencia')
    op.drop_table('cuentas_financieras')
    op.execute('DROP TYPE IF EXISTS tipocuenta')
