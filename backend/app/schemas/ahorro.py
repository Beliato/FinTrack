from datetime import date

from pydantic import BaseModel

from app.models.usuario import Moneda


class BolsilloCreate(BaseModel):
    nombre: str
    moneda: Moneda = Moneda.CRC


class BolsilloOut(BaseModel):
    id: int
    nombre: str
    moneda: Moneda
    saldo_actual: float

    model_config = {"from_attributes": True}


class MovimientoCreate(BaseModel):
    fecha: date
    monto: float
    descripcion: str | None = None


class MovimientoOut(BaseModel):
    id: int
    bolsillo_id: int
    fecha: date
    monto: float
    descripcion: str | None

    model_config = {"from_attributes": True}


class LedgerOut(BaseModel):
    bolsillo: BolsilloOut
    movimientos: list[MovimientoOut]
    total_paginas: int
    pagina: int
