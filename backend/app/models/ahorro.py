from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.usuario import Moneda


class BolsilloAhorro(Base):
    __tablename__ = "bolsillos_ahorro"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    nombre: Mapped[str] = mapped_column(String(255))
    moneda: Mapped[Moneda] = mapped_column(Enum(Moneda), default=Moneda.CRC)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    cliente: Mapped["Cliente"] = relationship(back_populates="bolsillos")
    movimientos: Mapped[list["MovimientoAhorro"]] = relationship(
        back_populates="bolsillo", cascade="all, delete-orphan", order_by="MovimientoAhorro.fecha"
    )


class MovimientoAhorro(Base):
    __tablename__ = "movimientos_ahorro"

    id: Mapped[int] = mapped_column(primary_key=True)
    bolsillo_id: Mapped[int] = mapped_column(ForeignKey("bolsillos_ahorro.id"))
    fecha: Mapped[date] = mapped_column(Date)
    monto: Mapped[float] = mapped_column(Numeric(15, 2))  # positivo=depósito, negativo=retiro
    descripcion: Mapped[str | None] = mapped_column(Text)
    # Back-link 1:1 con el movimiento de presupuesto que originó este movimiento
    # de ahorro (depósito o pago desde ahorro). NULL = movimiento creado solo
    # desde la pantalla de ahorros. Sirve para sincronizar borrados.
    movimiento_presupuesto_id: Mapped[int | None] = mapped_column(
        ForeignKey("movimientos_presupuesto.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    bolsillo: Mapped["BolsilloAhorro"] = relationship(back_populates="movimientos")
