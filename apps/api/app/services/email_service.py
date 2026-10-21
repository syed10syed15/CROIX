import httpx
from ..config import settings


def send_email(to: str, subject: str, html: str) -> None:
    if settings.email_provider == "console" or not settings.resend_api_key:
        print(f"[XENO EMAIL] to={to} subject={subject}\n{html}")
        return
    if settings.email_provider == "resend":
        response = httpx.post("https://api.resend.com/emails", headers={"Authorization": f"Bearer {settings.resend_api_key}", "Content-Type": "application/json"}, json={"from": settings.email_from, "to": [to], "subject": subject, "html": html}, timeout=10.0)
        response.raise_for_status()
