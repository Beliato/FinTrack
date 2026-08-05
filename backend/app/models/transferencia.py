"""
Plan de transferencias / pagos del mes — la capa de ejecución sobre el
presupuesto (la "segunda hoja" del hogar).

- CuentaFinanciera: catálogo de cuentas del cliente (origen/destino), con tipo.
- PlanTransferencia: ruteo recurrente por rubro (origen → destino + día de pago).
- EjecucionTransferencia: estado mensual del plan (¿ya se hizo? + monto real).

El `monto_real` de una ejecución se materializa como un MovimientoPresupuesto
sobre el rubro del plan, de modo que el `ejecutado` se recalcula con la misma
maquinaria existente (una sola fuente de verdad).
"""
from datetime import date, datetime, timezone
import enum

from sqlalchemy import (
    Boolean, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.usuario import Moneda


class TipoCuenta(str, enum.Enum):
    PLANILLA = "PLANILLA"          # cuenta donde cae el salario (origen típico)
    CORRIENTE = "CORRIENTE"        # cuenta corriente/ahorro general (destino)
    AHORRO = "AHORRO"             # cuenta destinada a un ahorro/provisión
    TARJETA = "TARJETA"           # tarjeta de crédito
    EFECTIVO = "EFECTIVO"         # efectivo
    PAGO_DIRECTO = "PAGO_DIRECTO"  # débito automático del banco (no se retiene plata)


class CuentaFinanciera(Base):
    __tablename__ = "cuentas_financieras"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    nombre: Mapped[str] = mapped_column(String(255))
    tipo: Mapped[TipoCuenta] = mapped_column(Enum(TipoCuenta), default=TipoCuenta.CORRIENTE)
    moneda: Mapped[Moneda] = mapped_column(Enum(Moneda), default=Moneda.CRC)
    # Ingreso mensual esperado en la cuenta (p.ej. salario en una cuenta planilla).
    # Alimenta el resumen de fondeo por cuenta origen. NULL = sin ingreso definido.
    ingreso_mensual: Mapped[float | None] = mapped_column(Numeric(15, 2), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    cliente: Mapped["Cliente"] = relationship()


class PlanTransferencia(Base):
    """Ruteo recurrente de un rubro. 1 por rubro en v1 (rubro_id único)."""
    __tablename__ = "planes_transferencia"
    __table_args__ = (UniqueConstraint("rubro_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    rubro_id: Mapped[int] = mapped_column(ForeignKey("rubros_presupuesto.id", ondelete="CASCADE"))
    cuenta_origen_id: Mapped[int | None] = mapped_column(
        ForeignKey("cuentas_financieras.id"), nullable=True
    )
    cuenta_destino_id: Mapped[int | None] = mapped_column(
        ForeignKey("cuentas_financieras.id"), nullable=True
    )
    dia_pago: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1-31
    # True: la transferencia es un pago real → su monto real alimenta el ejecutado
    # del rubro. False: es solo mover dinero entre cuentas (tesorería) → se lleva
    # en el checklist y el fondeo, pero NO cuenta como gasto del presupuesto.
    cuenta_como_gasto: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    rubro: Mapped["RubroPresupuesto"] = relationship()
    cuenta_origen: Mapped["CuentaFinanciera"] = relationship(foreign_keys=[cuenta_origen_id])
    cuenta_destino: Mapped["CuentaFinanciera"] = relationship(foreign_keys=[cuenta_destino_id])
    ejecuciones: Mapped[list["EjecucionTransferencia"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )


class EjecucionTransferencia(Base):
    """Estado mensual de un plan: ¿ya se efectuó? + monto real del mes."""
    __tablename__ = "ejecuciones_transferencia"
    __table_args__ = (UniqueConstraint("plan_id", "anio", "mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("planes_transferencia.id", ondelete="CASCADE"))
    anio: Mapped[int] = mapped_column(Integer)
    mes: Mapped[int] = mapped_column(Integer)  # 1-12
    efectuada: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    monto_real: Mapped[float | None] = mapped_column(Numeric(15, 2), nullable=True)
    fecha_efectuada: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Movimiento de presupuesto generado a partir del monto_real (write-through al
    # ejecutado). NULL mientras no haya monto real. Sirve para actualizar/borrar.
    movimiento_id: Mapped[int | None] = mapped_column(
        ForeignKey("movimientos_presupuesto.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    plan: Mapped["PlanTransferencia"] = relationship(back_populates="ejecuciones")
