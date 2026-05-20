from pydantic import BaseModel

from app.models.meta import Plazo, TipoSeguimiento
from app.models.usuario import Moneda


class MetaBase(BaseModel):
    nombre: str
    anio_objetivo: int | None = None
    valor_objetivo: float | None = None
    moneda: Moneda = Moneda.CRC
    plazo: Plazo = Plazo.CORTO
    en_progreso: bool = False
    bolsillo_id: int | None = None
    rubro_id: int | None = None
    tipo_seguimiento: TipoSeguimiento = TipoSeguimiento.AHORRO
    descripcion: str | None = None


class MetaCreate(MetaBase):
    pass


class MetaUpdate(BaseModel):
    nombre: str | None = None
    anio_objetivo: int | None = None
    valor_objetivo: float | None = None
    plazo: Plazo | None = None
    en_progreso: bool | None = None
    bolsillo_id: int | None = None
    rubro_id: int | None = None
    tipo_seguimiento: TipoSeguimiento | None = None
    descripcion: str | None = None


class MetaOut(MetaBase):
    id: int
    cliente_id: int
    saldo_bolsillo: float | None = None
    acumulado_rubro: float | None = None
    rubro_nombre: str | None = None

    model_config = {"from_attributes": True}
