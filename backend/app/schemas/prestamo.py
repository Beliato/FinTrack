from pydantic import BaseModel

from app.models.usuario import Moneda


class PrestamoBase(BaseModel):
    nombre: str
    saldo_actual: float
    tasa_interes: float | None = None
    cuotas_pagadas: int | None = None
    cuotas_totales: int | None = None
    cuota_mensual: float | None = None
    moneda: Moneda = Moneda.CRC


class PrestamoCreate(PrestamoBase):
    pass


class PrestamoUpdate(BaseModel):
    nombre: str | None = None
    saldo_actual: float | None = None
    tasa_interes: float | None = None
    cuotas_pagadas: int | None = None
    cuotas_totales: int | None = None
    cuota_mensual: float | None = None


class PrestamoOut(PrestamoBase):
    id: int
    cliente_id: int

    model_config = {"from_attributes": True}
