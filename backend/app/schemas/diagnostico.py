from datetime import datetime

from pydantic import BaseModel


class DiagnosticoBase(BaseModel):
    metodo_financiero: str | None = None
    sentimiento: str | None = None
    ingresos_fijos: str | None = None
    conoce_finanzas: str | None = None
    hace_presupuesto: str | None = None
    revisa_finanzas: str | None = None
    tiene_emprendimiento: str | None = None
    cuentas_separadas: str | None = None
    objetivo_asesoria: str | None = None
    que_cambiar: str | None = None
    referido_por: str | None = None
    es_padre_madre: str | None = None
    num_hijos: str | None = None
    responsable_finanzas: str | None = None


class DiagnosticoOut(DiagnosticoBase):
    id: int
    cliente_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class RecomendacionCreate(BaseModel):
    contenido: str


class RecomendacionOut(BaseModel):
    id: int
    cliente_id: int
    asesor_id: int
    contenido: str
    created_at: datetime

    model_config = {"from_attributes": True}
