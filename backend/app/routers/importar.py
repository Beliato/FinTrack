import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import check_acceso_cliente, require_asesor
from app.models.usuario import Usuario
from app.services.excel_import import importar_excel

router = APIRouter(prefix="/importar", tags=["importar"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
XLSX_MAGIC = b"PK\x03\x04"           # ZIP magic number (XLSX = ZIP + OOXML)


@router.post("/excel")
async def importar_desde_excel(
    cliente_id: int = Form(...),
    archivo: UploadFile = File(...),
    asesor: Usuario = Depends(require_asesor),
    db: Session = Depends(get_db),
):
    # Verificar que el cliente pertenece a este asesor
    check_acceso_cliente(cliente_id, asesor, db)

    # Validar extensión
    if not (archivo.filename or "").lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Solo se aceptan archivos .xlsx")

    content = await archivo.read()

    # Validar tamaño
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="El archivo supera el límite de 10 MB")

    # Validar magic number (XLSX es un ZIP)
    if not content.startswith(XLSX_MAGIC):
        raise HTTPException(status_code=400, detail="El archivo no es un XLSX válido")

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        resumen = importar_excel(db, cliente_id, str(tmp_path))
        return {"ok": True, "resumen": resumen}
    finally:
        tmp_path.unlink(missing_ok=True)
