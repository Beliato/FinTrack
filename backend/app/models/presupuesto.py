from datetime import date, datetime, timezone
import enum

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.usuario import Moneda


class NombreCategoria(str, enum.Enum):
    """Catálogo de categorías "de fábrica". Ya NO restringe lo que se guarda:
    el nombre de una categoría es texto libre (ver CategoriaPresupuesto.nombre).
    Se conserva para la plantilla, el onboarding y para derivar el tipo por
    defecto de las categorías integradas."""
    INGRESOS = "INGRESOS"
    AHORROS_PROVISIONES = "AHORROS_PROVISIONES"
    VIVIENDA = "VIVIENDA"
    SERVICIOS = "SERVICIOS"
    MEDICINA = "MEDICINA"
    MOVILIDAD = "MOVILIDAD"
    ALIMENTACION = "ALIMENTACION"
    CREDITOS = "CREDITOS"
    RECREACION = "RECREACION"
    MASCOTAS = "MASCOTAS"
    REGALOS = "REGALOS"
    OTROS = "OTROS"
    IMPREVISTOS = "IMPREVISTOS"


class TipoCategoria(str, enum.Enum):
    """Clasificación de una categoría para el cálculo del saldo del mes
    (saldo = ingresos − ahorros − gastos). Reemplaza a la señal que antes daba
    el nombre fijo, ahora que el nombre es libre."""
    INGRESO = "INGRESO"
    AHORRO = "AHORRO"
    GASTO = "GASTO"


def tipo_categoria_default(nombre) -> "TipoCategoria":
    """Tipo por defecto a partir del nombre (sirve para las categorías de
    fábrica; las personalizadas caen en GASTO)."""
    val = nombre.value if hasattr(nombre, "value") else (nombre or "")
    if val == NombreCategoria.INGRESOS.value:
        return TipoCategoria.INGRESO
    if val == NombreCategoria.AHORROS_PROVISIONES.value:
        return TipoCategoria.AHORRO
    return TipoCategoria.GASTO


class Presupuesto(Base):
    __tablename__ = "presupuestos"
    __table_args__ = (UniqueConstraint("cliente_id", "anio"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    anio: Mapped[int] = mapped_column(Integer)
    moneda: Mapped[Moneda] = mapped_column(Enum(Moneda), default=Moneda.CRC)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    cliente: Mapped["Cliente"] = relationship(back_populates="presupuestos")
    categorias: Mapped[list["CategoriaPresupuesto"]] = relationship(
        back_populates="presupuesto", cascade="all, delete-orphan", order_by="CategoriaPresupuesto.orden"
    )


class CategoriaPresupuesto(Base):
    __tablename__ = "categorias_presupuesto"

    id: Mapped[int] = mapped_column(primary_key=True)
    presupuesto_id: Mapped[int] = mapped_column(ForeignKey("presupuestos.id"))
    # Nombre libre. Las categorías de fábrica guardan el valor de NombreCategoria
    # (p.ej. "VIVIENDA"); las personalizadas guardan su nombre tal cual ("Bebé").
    nombre: Mapped[str] = mapped_column(String(100))
    # Clasificación para los cálculos (ingreso / ahorro / gasto).
    tipo: Mapped[TipoCategoria] = mapped_column(
        Enum(TipoCategoria), default=TipoCategoria.GASTO, server_default="GASTO", nullable=False
    )
    orden: Mapped[int] = mapped_column(Integer, default=0)

    def __init__(self, **kw):
        # Normaliza un nombre de fábrica (enum) a texto y, si no se indicó el
        # tipo, lo deriva del nombre. Un tipo explícito siempre manda.
        nombre = kw.get("nombre")
        if isinstance(nombre, NombreCategoria):
            kw["nombre"] = nombre.value
        if kw.get("tipo") is None and nombre is not None:
            kw["tipo"] = tipo_categoria_default(nombre)
        super().__init__(**kw)

    presupuesto: Mapped["Presupuesto"] = relationship(back_populates="categorias")
    rubros: Mapped[list["RubroPresupuesto"]] = relationship(
        back_populates="categoria", cascade="all, delete-orphan", order_by="RubroPresupuesto.orden"
    )


class TipoMovimiento(str, enum.Enum):
    GASTO = "GASTO"
    INGRESO = "INGRESO"


class RubroPresupuesto(Base):
    __tablename__ = "rubros_presupuesto"

    id: Mapped[int] = mapped_column(primary_key=True)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias_presupuesto.id"))
    nombre: Mapped[str] = mapped_column(String(255))
    orden: Mapped[int] = mapped_column(Integer, default=0)
    # Oculto: se saca de la vista activa (p.ej. un préstamo ya pagado) pero se
    # conserva con todo su histórico. No afecta cálculos de meses pasados.
    oculto: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )

    categoria: Mapped["CategoriaPresupuesto"] = relationship(back_populates="rubros")
    valores: Mapped[list["ValorMensual"]] = relationship(
        back_populates="rubro", cascade="all, delete-orphan"
    )
    movimientos: Mapped[list["MovimientoPresupuesto"]] = relationship(
        back_populates="rubro", cascade="all, delete-orphan"
    )


class ValorMensual(Base):
    __tablename__ = "valores_mensuales"
    __table_args__ = (UniqueConstraint("rubro_id", "mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    rubro_id: Mapped[int] = mapped_column(ForeignKey("rubros_presupuesto.id"))
    mes: Mapped[int] = mapped_column(Integer)  # 1-12
    presupuestado: Mapped[float | None] = mapped_column(Numeric(15, 2))
    ejecutado: Mapped[float | None] = mapped_column(Numeric(15, 2))

    rubro: Mapped["RubroPresupuesto"] = relationship(back_populates="valores")


FRECUENCIAS_ESTANDAR = ("QUINCENAL", "BISEMANAL", "MENSUAL", "TRIMESTRAL", "SEMESTRAL", "ANUAL")


class MovimientoPresupuesto(Base):
    __tablename__ = "movimientos_presupuesto"

    id: Mapped[int] = mapped_column(primary_key=True)
    rubro_id: Mapped[int] = mapped_column(ForeignKey("rubros_presupuesto.id"))
    mes: Mapped[int] = mapped_column(Integer)  # 1-12
    tipo: Mapped[TipoMovimiento] = mapped_column(Enum(TipoMovimiento), default=TipoMovimiento.GASTO)
    monto: Mapped[float] = mapped_column(Numeric(15, 2), nullable=False)
    # Moneda en la que está expresado `monto`. NULL = moneda del presupuesto
    # (default histórico: todos los movimientos previos quedan así → factor 1).
    moneda: Mapped[Moneda | None] = mapped_column(Enum(Moneda), nullable=True)
    # Tipo de cambio (CRC por USD) usado al registrar, para auditoría y para
    # convertir al calcular el ejecutado. NULL cuando moneda == moneda presupuesto.
    tipo_cambio: Mapped[float | None] = mapped_column(Numeric(12, 4), nullable=True)
    descripcion: Mapped[str | None] = mapped_column(String(500))
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    # frecuencia_recurrencia reemplaza el antiguo bool recurrente.
    # Null = no recurrente. Valores estándar: QUINCENAL, BISEMANAL, MENSUAL,
    # TRIMESTRAL, SEMESTRAL, ANUAL. También acepta etiquetas custom del usuario.
    frecuencia_recurrencia: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Vínculo con un bolsillo de ahorro (depósito a / pago desde un ahorro).
    # NULL = movimiento normal sin relación con ahorros.
    bolsillo_id: Mapped[int | None] = mapped_column(
        ForeignKey("bolsillos_ahorro.id"), nullable=True
    )
    # True cuando el gasto fue cubierto con dinero de un ahorro: se lista en los
    # movimientos pero se EXCLUYE del cálculo del ejecutado (y del saldo del mes),
    # porque esa plata ya se contabilizó como ahorro cuando se apartó.
    cubierto_por_ahorro: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    rubro: Mapped["RubroPresupuesto"] = relationship(back_populates="movimientos")
