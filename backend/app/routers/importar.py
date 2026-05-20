import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_asesor
from app.models.usuario import Usuario
from app.services.excel_import import importar_excel

router = APIRouter(prefix="/importar", tags=["importar"])


@router.post("/excel")
async def importar_desde_excel(
    cliente_id: int = Form(...),
    archivo: UploadFile = File(...),
    asesor: Usuario = Depends(require_asesor),
    db: Session = Depends(get_db),
):
    if not archivo.filename.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Solo se aceptan archivos .xlsx")

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        content = await archivo.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        resumen = importar_excel(db, cliente_id, str(tmp_path))
        return {"ok": True, "resumen": resumen}
    finally:
        tmp_path.unlink(missing_ok=True)
