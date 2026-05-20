from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.usuario import Moneda


class Prestamo(Base):
    __tablename__ = "prestamos"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    nombre: Mapped[str] = mapped_column(String(255))
    saldo_actual: Mapped[float] = mapped_column(Numeric(15, 2))
    tasa_interes: Mapped[float | None] = mapped_column(Numeric(6, 4))  # ej: 0.0711 = 7.11%
    cuotas_pagadas: Mapped[int | None] = mapped_column(Integer)
    cuotas_totales: Mapped[int | None] = mapped_column(Integer)
    cuota_mensual: Mapped[float | None] = mapped_column(Numeric(15, 2))
    moneda: Mapped[Moneda] = mapped_column(Enum(Moneda), default=Moneda.CRC)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    cliente: Mapped["Cliente"] = relationship(back_populates="prestamos")
