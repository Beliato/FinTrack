from datetime import datetime, timezone
import enum

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.usuario import Moneda


class Plazo(str, enum.Enum):
    CORTO = "CORTO"
    MEDIANO = "MEDIANO"
    LARGO = "LARGO"


class TipoSeguimiento(str, enum.Enum):
    AHORRO = "AHORRO"    # acumula hacia el objetivo
    CREDITO = "CREDITO"  # resta del saldo inicial (deuda que se paga)


class Meta(Base):
    __tablename__ = "metas"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    nombre: Mapped[str] = mapped_column(String(255))
    anio_objetivo: Mapped[int | None] = mapped_column(Integer)
    valor_objetivo: Mapped[float | None] = mapped_column(Numeric(15, 2))
    moneda: Mapped[Moneda] = mapped_column(Enum(Moneda), default=Moneda.CRC)
    plazo: Mapped[Plazo] = mapped_column(Enum(Plazo), default=Plazo.CORTO)
    en_progreso: Mapped[bool] = mapped_column(Boolean, default=False)
    bolsillo_id: Mapped[int | None] = mapped_column(ForeignKey("bolsillos_ahorro.id"), nullable=True)
    rubro_id: Mapped[int | None] = mapped_column(ForeignKey("rubros_presupuesto.id"), nullable=True)
    tipo_seguimiento: Mapped[TipoSeguimiento] = mapped_column(
        Enum(TipoSeguimiento), default=TipoSeguimiento.AHORRO
    )
    descripcion: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    cliente: Mapped["Cliente"] = relationship(back_populates="metas")
    bolsillo: Mapped["BolsilloAhorro | None"] = relationship()
    rubro: Mapped["RubroPresupuesto | None"] = relationship()
