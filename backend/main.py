from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import auth, clientes, presupuesto, ahorros, prestamos, metas, diagnostico, importar, prediccion

app = FastAPI(title="FinTrack API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(clientes.router)
app.include_router(presupuesto.router)
app.include_router(ahorros.router)
app.include_router(prestamos.router)
app.include_router(metas.router)
app.include_router(diagnostico.router)
app.include_router(diagnostico.recom_router)
app.include_router(importar.router)
app.include_router(prediccion.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": "FinTrack API"}
