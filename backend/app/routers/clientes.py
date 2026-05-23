from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_asesor
from app.core.security import hash_password
from app.models.cliente import Cliente
from app.models.usuario import Rol, Usuario
from app.schemas.cliente import ClienteCreate, ClienteOut, ClienteResumen, ClienteUpdate

router = APIRouter(prefix="/clientes", tags=["clientes"])


@router.get("", response_model=list[ClienteResumen])
def listar_clientes(
    asesor: Usuario = Depends(require_asesor),
    db: Session = Depends(get_db),
):
    clientes = db.query(Cliente).filter(Cliente.asesor_id == asesor.id).all()
    return [
        ClienteResumen(
            id=c.id,
            nombre=c.usuario.nombre,
            email=c.usuario.email,
            pais=c.pais,
        )
        for c in clientes
    ]


@router.post("", response_model=ClienteOut, status_code=201)
def crear_cliente(
    body: ClienteCreate,
    asesor: Usuario = Depends(require_asesor),
    db: Session = Depends(get_db),
):
    existing = db.query(Usuario).filter(Usuario.email == body.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email ya registrado")

    usuario = Usuario(
        email=body.email,
        hashed_password=hash_password(body.password),
        nombre=body.nombre,
        rol=Rol.CLIENTE,
    )
    db.add(usuario)
    db.flush()

    cliente = Cliente(
        usuario_id=usuario.id,
        asesor_id=asesor.id,
        pais=body.pais,
        celular=body.celular,
        instagram=body.instagram,
    )
    db.add(cliente)
    db.commit()
    db.refresh(cliente)
    return cliente


@router.get("/{cliente_id}", response_model=ClienteOut)
def obtener_cliente(
    cliente_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.rol == Rol.CLIENTE and cliente.usuario_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    if current_user.rol == Rol.ASESOR and cliente.asesor_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    return cliente


@router.patch("/{cliente_id}/reset-password", status_code=204)
def resetear_password(
    cliente_id: int,
    body: dict,
    asesor: Usuario = Depends(require_asesor),
    db: Session = Depends(get_db),
):
    """Permite al asesor resetear la contraseña de un cliente."""
    cliente = db.query(Cliente).filter(
        Cliente.id == cliente_id, Cliente.asesor_id == asesor.id
    ).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    nueva = body.get("nueva_password", "")
    if len(nueva) < 6:
        raise HTTPException(status_code=400, detail="La contraseña debe tener al menos 6 caracteres")
    cliente.usuario.hashed_password = hash_password(nueva)
    db.commit()


@router.put("/{cliente_id}", response_model=ClienteOut)
def actualizar_cliente(
    cliente_id: int,
    body: ClienteUpdate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.rol == Rol.CLIENTE and cliente.usuario_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    if current_user.rol == Rol.ASESOR and cliente.asesor_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(cliente, field, val)
    db.commit()
    db.refresh(cliente)
    return cliente
