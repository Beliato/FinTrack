from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Diagnostico(Base):
    __tablename__ = "diagnosticos"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), unique=True)
    metodo_financiero: Mapped[str | None] = mapped_column(Text)
    sentimiento: Mapped[str | None] = mapped_column(Text)
    ingresos_fijos: Mapped[str | None] = mapped_column(Text)
    conoce_finanzas: Mapped[str | None] = mapped_column(Text)
    hace_presupuesto: Mapped[str | None] = mapped_column(Text)
    revisa_finanzas: Mapped[str | None] = mapped_column(Text)
    tiene_emprendimiento: Mapped[str | None] = mapped_column(Text)
    cuentas_separadas: Mapped[str | None] = mapped_column(Text)
    objetivo_asesoria: Mapped[str | None] = mapped_column(Text)
    que_cambiar: Mapped[str | None] = mapped_column(Text)
    referido_por: Mapped[str | None] = mapped_column(Text)
    es_padre_madre: Mapped[str | None] = mapped_column(Text)
    num_hijos: Mapped[str | None] = mapped_column(Text)
    responsable_finanzas: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    cliente: Mapped["Cliente"] = relationship(back_populates="diagnostico")


class Recomendacion(Base):
    __tablename__ = "recomendaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    asesor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    contenido: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    cliente: Mapped["Cliente"] = relationship(back_populates="recomendaciones")
