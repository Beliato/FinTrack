from datetime import datetime, timezone
import enum

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Rol(str, enum.Enum):
    ASESOR = "ASESOR"
    CLIENTE = "CLIENTE"
    INDEPENDIENTE = "INDEPENDIENTE"


class Moneda(str, enum.Enum):
    CRC = "CRC"
    USD = "USD"


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    nombre: Mapped[str] = mapped_column(String(255))
    rol: Mapped[Rol] = mapped_column(Enum(Rol), default=Rol.CLIENTE)
    moneda_preferida: Mapped[Moneda] = mapped_column(Enum(Moneda), default=Moneda.CRC)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    cliente: Mapped["Cliente"] = relationship(
        back_populates="usuario", uselist=False, foreign_keys="[Cliente.usuario_id]"
    )
    clientes_asesorados: Mapped[list["Cliente"]] = relationship(
        back_populates="asesor", foreign_keys="Cliente.asesor_id"
    )
    recurrencias_custom: Mapped[list["RecurrenciaCustom"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan"
    )


class RecurrenciaCustom(Base):
    __tablename__ = "recurrencias_custom"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    nombre: Mapped[str] = mapped_column(String(100))
    # Intervalo en días (ej: 15 para quincenal, 45 para "cada 45 días"). Opcional.
    dias: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    usuario: Mapped["Usuario"] = relationship(back_populates="recurrencias_custom")
