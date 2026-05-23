"""
Endpoint público para tipo de cambio CRC/USD.
Consume la API de Hacienda (https://api.hacienda.go.cr/indicadores/tc)
y cachea el resultado 1 hora para no saturar la fuente.
"""
import time

import httpx
from fastapi import APIRouter

router = APIRouter(prefix="/configuracion", tags=["configuracion"])

_cache: dict = {"venta": 520.0, "compra": 510.0, "ts": 0.0}
_TTL = 3600.0


@router.get("/tipo-cambio")
async def tipo_cambio():
    if time.time() - _cache["ts"] < _TTL:
        return {"venta": _cache["venta"], "compra": _cache["compra"], "fuente": "cache"}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get("https://api.hacienda.go.cr/indicadores/tc")
            d = r.json()
            dolar = d.get("dolar", {})
            _cache["venta"] = float(dolar.get("venta", {}).get("valor", 520))
            _cache["compra"] = float(dolar.get("compra", {}).get("valor", 510))
            _cache["ts"] = time.time()
            return {"venta": _cache["venta"], "compra": _cache["compra"], "fuente": "hacienda"}
    except Exception:
        return {"venta": _cache["venta"], "compra": _cache["compra"], "fuente": "fallback"}
