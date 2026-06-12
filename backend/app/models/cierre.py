from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CierreMes(Base):
    """Registro histórico de un cierre de mes ejecutado por el usuario.

    Un cierre por (cliente, anio, mes): re-cerrar el mismo mes reemplaza el
    registro anterior (el cierre es idempotente, no un ledger de intentos).
    `ajustes` guarda el detalle aplicado para auditoría:
    [{rubro_id, rubro_nombre, categoria, valor_anterior, nuevo_valor}, ...]
    """
    __tablename__ = "cierres_mes"
    __table_args__ = (UniqueConstraint("cliente_id", "anio", "mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    anio: Mapped[int] = mapped_column(Integer)
    mes: Mapped[int] = mapped_column(Integer)  # 1-12
    estado: Mapped[str] = mapped_column(String(20))  # SUPERAVIT | DEFICIT | EQUILIBRIO
    saldo: Mapped[float] = mapped_column(Numeric(15, 2))
    total_ingresos: Mapped[float] = mapped_column(Numeric(15, 2))
    total_ahorros: Mapped[float] = mapped_column(Numeric(15, 2))
    total_gastos: Mapped[float] = mapped_column(Numeric(15, 2))
    # Ajustes aceptados y aplicados al mes siguiente en este cierre.
    ajustes: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    cliente: Mapped["Cliente"] = relationship()
