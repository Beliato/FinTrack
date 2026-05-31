from datetime import date

from pydantic import BaseModel, Field

from app.models.presupuesto import NombreCategoria, TipoMovimiento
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
    valores: list[ValorMensualOut]

    model_config = {"from_attributes": True}


class CategoriaOut(BaseModel):
    id: int
    nombre: NombreCategoria
    orden: int
    rubros: list[RubroOut]

    model_config = {"from_attributes": True}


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
    nombre: NombreCategoria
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

    model_config = {"from_attributes": True}


class MovimientosPaginados(BaseModel):
    items: list[MovimientoOut]
    total: int
    pagina: int
    total_paginas: int
