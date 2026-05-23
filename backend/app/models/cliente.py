from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), unique=True)
    asesor_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    pais: Mapped[str | None] = mapped_column(String(100))
    celular: Mapped[str | None] = mapped_column(String(50))
    instagram: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    usuario: Mapped["Usuario"] = relationship(back_populates="cliente", foreign_keys=[usuario_id])
    asesor: Mapped["Usuario"] = relationship(back_populates="clientes_asesorados", foreign_keys=[asesor_id])
    diagnostico: Mapped["Diagnostico"] = relationship(back_populates="cliente", uselist=False)
    recomendaciones: Mapped[list["Recomendacion"]] = relationship(back_populates="cliente")
    presupuestos: Mapped[list["Presupuesto"]] = relationship(back_populates="cliente")
    bolsillos: Mapped[list["BolsilloAhorro"]] = relationship(back_populates="cliente")
    prestamos: Mapped[list["Prestamo"]] = relationship(back_populates="cliente")
    metas: Mapped[list["Meta"]] = relationship(back_populates="cliente")
