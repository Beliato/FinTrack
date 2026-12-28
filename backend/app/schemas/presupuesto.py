from datetime import date

from pydantic import BaseModel, Field

from app.models.presupuesto import NombreCategoria, TipoCategoria, TipoMovimiento
from app.models.usuario import Moneda


class ValorMensualOut(BaseModel):
    mes: int
    presupuestado: float | None
    ejecutado: float | None

    model_config = {"from_attributes": True}


class ValorMensualUpdate(BaseModel):
    ejecutado: float | None = None


class ValorPresupuestadoUpdate(BaseModel):
    presupuestado: float | None = None


MES_FIELD = Field(ge=1, le=12, description="Mes del año (1-12)")


class RubroCreate(BaseModel):
    nombre: str


class RubroOut(BaseModel):
    id: int
    nombre: str
    orden: int
    oculto: bool
    valores: list[ValorMensualOut]

    model_config = {"from_attributes": True}


class RubroVisibilidadUpdate(BaseModel):
    oculto: bool


class CategoriaOut(BaseModel):
    id: int
    nombre: str
    tipo: TipoCategoria
    orden: int
    rubros: list[RubroOut]

    model_config = {"from_attributes": True}


class CategoriaCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    tipo: TipoCategoria = TipoCategoria.GASTO


class CategoriaRename(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)


class PresupuestoOut(BaseModel):
    id: int
    cliente_id: int
    anio: int
    moneda: Moneda
    categorias: list[CategoriaOut]

    model_config = {"from_attributes": True}


class RubroInput(BaseModel):
    nombre: str
    valores: list[ValorMensualOut]


class CategoriaInput(BaseModel):
    nombre: str
    tipo: TipoCategoria | None = None
    rubros: list[RubroInput]


class PresupuestoCreate(BaseModel):
    anio: int
    moneda: Moneda = Moneda.CRC
    categorias: list[CategoriaInput]


class ResumenMensual(BaseModel):
    mes: int
    total_ingresos: float
    total_ahorros: float
    total_gastos: float
    saldo: float
    estado: str  # SUPERAVIT | DEFICIT | EQUILIBRIO


class ResumenAnual(BaseModel):
    anio: int
    moneda: Moneda
    meses: list[ResumenMensual]


class MovimientoCreate(BaseModel):
    rubro_id: int
    mes: int = MES_FIELD
    tipo: TipoMovimiento = TipoMovimiento.GASTO
    monto: float = Field(gt=0)
    descripcion: str | None = None
    fecha: date
    frecuencia_recurrencia: str | None = None  # null = no recurrente
    # Moneda en la que el usuario ingresa el monto. None = moneda del presupuesto.
    moneda: Moneda | None = None
    # Tipo de cambio (CRC por USD) al momento de registrar. Requerido solo si
    # `moneda` difiere de la del presupuesto.
    tipo_cambio: float | None = Field(default=None, gt=0)


class MovimientoUpdate(BaseModel):
    rubro_id: int | None = None
    mes: int | None = Field(default=None, ge=1, le=12)
    tipo: TipoMovimiento | None = None
    monto: float | None = Field(default=None, gt=0)
    descripcion: str | None = None
    fecha: date | None = None
    frecuencia_recurrencia: str | None = None


class MovimientoOut(BaseModel):
    id: int
    rubro_id: int
    mes: int
    tipo: TipoMovimiento
    monto: float
    descripcion: str | None
    fecha: date
    frecuencia_recurrencia: str | None
    moneda: Moneda | None
    tipo_cambio: float | None
    bolsillo_id: int | None
    cubierto_por_ahorro: bool

    model_config = {"from_attributes": True}


class DepositoAhorroCreate(BaseModel):
    """Apartar dinero a un bolsillo de ahorro desde el presupuesto.
    El rubro debe pertenecer a la categoría AHORROS/PROVISIONES."""
    rubro_id: int
    mes: int = MES_FIELD
    monto: float = Field(gt=0)
    fecha: date
    bolsillo_id: int
    descripcion: str | None = None
    # Tipo de cambio (CRC por USD), requerido solo si la moneda del bolsillo
    # difiere de la del presupuesto.
    tipo_cambio: float | None = Field(default=None, gt=0)


class PagoDesdeAhorroCreate(BaseModel):
    """Cubrir un gasto usando dinero de un bolsillo de ahorro.
    El gasto se lista pero no resta al saldo del mes (cubierto_por_ahorro)."""
    rubro_id: int
    mes: int = MES_FIELD
    monto: float = Field(gt=0)
    fecha: date
    bolsillo_id: int
    descripcion: str | None = None
    tipo_cambio: float | None = Field(default=None, gt=0)


class MovimientosPaginados(BaseModel):
    items: list[MovimientoOut]
    total: int
    pagina: int
    total_paginas: int
