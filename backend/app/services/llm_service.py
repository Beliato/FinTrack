"""
Integración con DeepSeek (API compatible con OpenAI).
Tres funciones principales:
  - generar_borrador_recomendacion: ayuda al asesor a redactar recomendaciones
  - generar_analisis_narrativo: explica el comportamiento financiero de un mes
  - generar_analisis_cierre: narra el resultado del cierre de mes
"""
import json
from openai import OpenAI

from app.core.config import settings

_DEEPSEEK_BASE_URL = "https://api.deepseek.com"
_MODEL = "deepseek-chat"
_MAX_TOKENS_BORRADOR = 600
_MAX_TOKENS_NARRATIVO = 350
_MAX_TOKENS_CIERRE = 450

_SYSTEM_BORRADOR = """Eres un asesor financiero personal con experiencia en finanzas para Costa Rica.
Tu tarea es redactar un borrador de recomendación personalizada para un cliente basándote
en sus datos financieros reales. El asesor humano revisará y ajustará el texto antes de publicarlo.

Lineamientos:
- Máximo 250 palabras.
- Tono profesional pero cercano, en primera persona del asesor ("Te recomiendo...", "Noté que...").
- Menciona datos concretos del cliente cuando estén disponibles.
- No inventes cifras ni datos que no estén en el contexto.
- Enfócate en 2-3 puntos de acción específicos y alcanzables.
- Escribe en español de Costa Rica."""

_SYSTEM_NARRATIVO = """Eres un asistente de análisis financiero.
Genera un análisis narrativo breve del mes financiero basado estrictamente en los datos recibidos.

Lineamientos:
- Máximo 120 palabras.
- Tono neutro e informativo, segunda persona ("Cerraste el mes...", "Tu mayor gasto fue...").
- Menciona el estado final (superávit/déficit), las categorías más destacadas y alguna observación relevante.
- No des consejos ni predicciones — solo describe lo que pasó.
- No inventes datos. Si algo no está en el contexto, no lo menciones.
- Escribe en español de Costa Rica."""


_SYSTEM_CIERRE = """Eres un asistente de análisis financiero personal.
Genera una narrativa breve del cierre de mes basada estrictamente en los datos recibidos.

Lineamientos:
- Máximo 150 palabras.
- Tono cercano y motivador, segunda persona ("Cerraste el mes...", "Lograste...").
- Empieza por el resultado (superávit/déficit/equilibrio) y su monto.
- Si hay rubros sobregirados, menciona los 2-3 más relevantes con sus montos.
- Si hay una racha (meses seguidos con el mismo resultado), destácala.
- Si hubo ajustes al presupuesto del mes siguiente, menciónalo en una frase.
- No inventes datos. Si algo no está en el contexto, no lo menciones.
- Escribe en español de Costa Rica."""


def _get_client() -> OpenAI:
    if not settings.DEEPSEEK_API_KEY:
        raise ValueError("DEEPSEEK_API_KEY no está configurada.")
    return OpenAI(api_key=settings.DEEPSEEK_API_KEY, base_url=_DEEPSEEK_BASE_URL)


def generar_borrador_recomendacion(contexto: dict) -> str:
    """
    Genera un borrador de recomendación para el asesor.
    contexto: dict con datos del cliente (diagnóstico, resumen financiero, bolsillos, metas, préstamos).
    """
    client = _get_client()
    prompt = f"Datos del cliente:\n{json.dumps(contexto, ensure_ascii=False, indent=2)}"

    response = client.chat.completions.create(
        model=_MODEL,
        max_tokens=_MAX_TOKENS_BORRADOR,
        temperature=0.7,
        messages=[
            {"role": "system", "content": _SYSTEM_BORRADOR},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content.strip()


def generar_analisis_narrativo(contexto: dict) -> str:
    """
    Genera un análisis narrativo del mes financiero.
    contexto: dict con resumen del mes (ingresos, gastos, ahorros, categorías).
    """
    client = _get_client()
    prompt = f"Datos del mes:\n{json.dumps(contexto, ensure_ascii=False, indent=2)}"

    response = client.chat.completions.create(
        model=_MODEL,
        max_tokens=_MAX_TOKENS_NARRATIVO,
        temperature=0.4,
        messages=[
            {"role": "system", "content": _SYSTEM_NARRATIVO},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content.strip()


def generar_analisis_cierre(contexto: dict) -> str:
    """
    Genera la narrativa del cierre de mes.
    contexto: dict con resumen del cierre (estado, montos, sobregirados, racha, ajustes).
    """
    client = _get_client()
    prompt = f"Datos del cierre:\n{json.dumps(contexto, ensure_ascii=False, indent=2)}"

    response = client.chat.completions.create(
        model=_MODEL,
        max_tokens=_MAX_TOKENS_CIERRE,
        temperature=0.5,
        messages=[
            {"role": "system", "content": _SYSTEM_CIERRE},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content.strip()
