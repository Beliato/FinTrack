from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_asesor
from app.models.cliente import Cliente
from app.models.diagnostico import Diagnostico, Recomendacion
from app.models.usuario import Rol, Usuario
from app.schemas.diagnostico import DiagnosticoBase, DiagnosticoOut, RecomendacionCreate, RecomendacionOut

router = APIRouter(prefix="/diagnostico", tags=["diagnostico"])


def _check(cliente_id: int, current_user: Usuario, db: Session):
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.rol == Rol.CLIENTE and cliente.usuario_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")


@router.get("/{cliente_id}", response_model=DiagnosticoOut | None)
def obtener(cliente_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    _check(cliente_id, current_user, db)
    return db.query(Diagnostico).filter(Diagnostico.cliente_id == cliente_id).first()


@router.put("/{cliente_id}", response_model=DiagnosticoOut)
def guardar(
    cliente_id: int,
    body: DiagnosticoBase,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _check(cliente_id, current_user, db)
    diag = db.query(Diagnostico).filter(Diagnostico.cliente_id == cliente_id).first()
    if diag:
        for k, v in body.model_dump().items():
            setattr(diag, k, v)
    else:
        diag = Diagnostico(cliente_id=cliente_id, **body.model_dump())
        db.add(diag)
    db.commit()
    db.refresh(diag)
    return diag


recom_router = APIRouter(prefix="/recomendaciones", tags=["recomendaciones"])


@recom_router.get("/{cliente_id}", response_model=list[RecomendacionOut])
def listar(cliente_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    _check(cliente_id, current_user, db)
    return db.query(Recomendacion).filter(Recomendacion.cliente_id == cliente_id).order_by(Recomendacion.created_at.desc()).all()


@recom_router.post("/{cliente_id}", response_model=RecomendacionOut, status_code=201)
def crear(
    cliente_id: int,
    body: RecomendacionCreate,
    asesor: Usuario = Depends(require_asesor),
    db: Session = Depends(get_db),
):
    _check(cliente_id, asesor, db)
    rec = Recomendacion(cliente_id=cliente_id, asesor_id=asesor.id, contenido=body.contenido)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec
