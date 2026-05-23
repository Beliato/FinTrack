import httpx

from app.core.config import settings


async def _send(to: str, subject: str, html: str) -> None:
    """Envía un email usando la API REST de Resend."""
    if not settings.RESEND_API_KEY:
        # En desarrollo sin clave configurada, solo logueamos
        print(f"[EMAIL] To: {to} | Subject: {subject}")
        return

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
            json={
                "from": settings.RESEND_FROM,
                "to": [to],
                "subject": subject,
                "html": html,
            },
            timeout=10,
        )
        resp.raise_for_status()


async def enviar_reset_password(to: str, nombre: str, token: str) -> None:
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:520px;margin:0 auto;padding:32px 24px">
      <h1 style="color:#6366f1;font-size:24px;margin-bottom:8px">FinTrack</h1>
      <p style="color:#374151;font-size:16px">Hola <strong>{nombre}</strong>,</p>
      <p style="color:#374151;font-size:15px">
        Recibimos una solicitud para restablecer tu contraseña.
        Este enlace expira en <strong>1 hora</strong>.
      </p>
      <div style="text-align:center;margin:32px 0">
        <a href="{reset_url}"
           style="background:#6366f1;color:#fff;padding:14px 32px;border-radius:8px;
                  text-decoration:none;font-weight:600;font-size:15px;display:inline-block">
          Restablecer contraseña
        </a>
      </div>
      <p style="color:#9ca3af;font-size:13px">
        Si no solicitaste este cambio, podés ignorar este correo.
        Tu contraseña no cambiará.
      </p>
      <hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0">
      <p style="color:#9ca3af;font-size:12px;text-align:center">FinTrack — Gestión Financiera Personal</p>
    </div>
    """
    await _send(to, "Restablecer contraseña — FinTrack", html)


async def enviar_bienvenida(to: str, nombre: str) -> None:
    login_url = f"{settings.FRONTEND_URL}/login"
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:520px;margin:0 auto;padding:32px 24px">
      <h1 style="color:#6366f1;font-size:24px;margin-bottom:8px">¡Bienvenido a FinTrack!</h1>
      <p style="color:#374151;font-size:16px">Hola <strong>{nombre}</strong>,</p>
      <p style="color:#374151;font-size:15px">
        Tu cuenta fue creada exitosamente. Ya podés ingresar y comenzar a gestionar
        tus finanzas personales.
      </p>
      <div style="text-align:center;margin:32px 0">
        <a href="{login_url}"
           style="background:#6366f1;color:#fff;padding:14px 32px;border-radius:8px;
                  text-decoration:none;font-weight:600;font-size:15px;display:inline-block">
          Ingresar a FinTrack
        </a>
      </div>
      <hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0">
      <p style="color:#9ca3af;font-size:12px;text-align:center">FinTrack — Gestión Financiera Personal</p>
    </div>
    """
    await _send(to, "Bienvenido a FinTrack", html)
