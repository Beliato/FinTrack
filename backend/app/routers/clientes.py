from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, get_current_user, require_asesor
from app.core.security import hash_password
from app.models.cierre import CierreMes
from app.models.cliente import Cliente
from app.models.presupuesto import (
    CategoriaPresupuesto, MovimientoPresupuesto, Presupuesto, RubroPresupuesto,
)
from app.models.usuario import Rol, Usuario
from app.schemas.cliente import ClienteCreate, ClienteOut, ClienteResumen, ClienteUpdate
from app.services.presupuesto_service import calcular_resumen_mes

router = APIRouter(prefix="/clientes", tags=["clientes"])


class ClienteEstadoMes(BaseModel):
    """Fila del tablero multi-cliente del asesor."""
    id: int
    nombre: str
    email: str
    pais: str | None
    # SUPERAVIT | DEFICIT | EQUILIBRIO | SIN_DATOS | SIN_PRESUPUESTO
    estado_mes: str
    saldo: float | None
    moneda: str | None
    # % de rubros presupuestados del mes que ya tienen ejecución registrada.
    pct_ejecucion: float | None
    ultima_actividad: str | None  # ISO; None = nunca registró movimientos
    mes_cerrado: bool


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


@router.get("/tablero", response_model=list[ClienteEstadoMes])
def tablero_clientes(
    anio: int | None = Query(default=None),
    mes: int | None = Query(default=None, ge=1, le=12),
    asesor: Usuario = Depends(require_asesor),
    db: Session = Depends(get_db),
):
    """Vista multi-cliente del asesor: estado del mes, % de ejecución registrada
    y última actividad de cada cliente. Por defecto usa el mes en curso."""
    hoy = datetime.now()
    anio = anio or hoy.year
    mes = mes or hoy.month

    clientes = db.query(Cliente).filter(Cliente.asesor_id == asesor.id).all()
    filas: list[ClienteEstadoMes] = []

    for c in clientes:
        presupuesto = next((p for p in c.presupuestos if p.anio == anio), None)

        estado = "SIN_PRESUPUESTO"
        saldo = None
        moneda = None
        pct = None
        if presupuesto is not None:
            moneda = presupuesto.moneda.value
            resumen = calcular_resumen_mes(presupuesto, mes)
            hay_datos = any(
                v.presupuestado is not None or v.ejecutado is not None
                for cat in presupuesto.categorias
                for r in cat.rubros
                for v in r.valores
                if v.mes == mes
            )
            if hay_datos:
                estado = resumen.estado
                saldo = round(resumen.saldo, 2)
                valores_mes = [
                    v
                    for cat in presupuesto.categorias
                    for r in cat.rubros
                    for v in r.valores
                    if v.mes == mes and v.presupuestado is not None and float(v.presupuestado) > 0
                ]
                if valores_mes:
                    con_ejecucion = sum(1 for v in valores_mes if v.ejecutado is not None)
                    pct = round(con_ejecucion / len(valores_mes) * 100, 1)
            else:
                estado = "SIN_DATOS"

        ultima = (
            db.query(func.max(MovimientoPresupuesto.created_at))
            .join(RubroPresupuesto, MovimientoPresupuesto.rubro_id == RubroPresupuesto.id)
            .join(CategoriaPresupuesto, RubroPresupuesto.categoria_id == CategoriaPresupuesto.id)
            .join(Presupuesto, CategoriaPresupuesto.presupuesto_id == Presupuesto.id)
            .filter(Presupuesto.cliente_id == c.id)
            .scalar()
        )

        cerrado = (
            db.query(CierreMes)
            .filter(CierreMes.cliente_id == c.id, CierreMes.anio == anio, CierreMes.mes == mes)
            .first()
            is not None
        )

        filas.append(ClienteEstadoMes(
            id=c.id,
            nombre=c.usuario.nombre,
            email=c.usuario.email,
            pais=c.pais,
            estado_mes=estado,
            saldo=saldo,
            moneda=moneda,
            pct_ejecucion=pct,
            ultima_actividad=ultima.isoformat() if ultima else None,
            mes_cerrado=cerrado,
        ))

    return filas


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
    check_acceso_cliente(cliente_id, current_user, db)
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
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
    check_acceso_cliente(cliente_id, current_user, db)
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(cliente, field, val)
    db.commit()
    db.refresh(cliente)
    return cliente
