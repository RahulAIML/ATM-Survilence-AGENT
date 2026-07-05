"""Notification dispatch: SMTP email, Twilio WhatsApp, browser (WebSocket).

Channels without credentials log a mock send and record status 'mocked',
so the pipeline is demonstrable without external accounts.
"""

from __future__ import annotations

import asyncio
import logging
import smtplib
from email.mime.text import MIMEText

from app.core.config import settings
from app.events.bus import event_bus

logger = logging.getLogger(__name__)


def _send_email_sync(subject: str, body: str) -> tuple[str, str]:
    if not settings.SMTP_USER or not settings.SMTP_PASS:
        logger.info("[MOCK EMAIL] %s — %s", subject, body[:120])
        return "mocked", "SMTP credentials not configured"
    try:
        to_addr = settings.ALERT_EMAIL_TO or settings.SMTP_USER
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_USER
        msg["To"] = to_addr
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.login(settings.SMTP_USER, settings.SMTP_PASS)
            server.sendmail(settings.SMTP_USER, to_addr, msg.as_string())
        return "sent", f"to {to_addr}"
    except Exception as exc:  # noqa: BLE001
        logger.error("Email send failed: %s", exc)
        return "failed", str(exc)


def _send_whatsapp_sync(body: str) -> tuple[str, str]:
    if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN or not settings.TWILIO_WHATSAPP_TO:
        logger.info("[MOCK WHATSAPP] %s", body[:120])
        return "mocked", "Twilio credentials not configured"
    try:
        from twilio.rest import Client

        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            from_=settings.TWILIO_WHATSAPP_FROM,
            to=settings.TWILIO_WHATSAPP_TO,
            body=body[:1500],
        )
        return "sent", message.sid
    except ImportError:
        return "failed", "twilio package not installed"
    except Exception as exc:  # noqa: BLE001
        logger.error("WhatsApp send failed: %s", exc)
        return "failed", str(exc)


async def dispatch_incident_alerts(incident_id: int, summary: str, threat_level: str,
                                   recommendation: str) -> list[dict]:
    """Send alerts on all channels; returns notification records for persistence."""
    subject = f"[AwareX {threat_level}] Incident #{incident_id}"
    body = (
        f"AwareX Security Alert — {threat_level}\n\n"
        f"Incident #{incident_id}\n{summary}\n\nRecommended action:\n{recommendation}"
    )

    email_status, email_detail = await asyncio.to_thread(_send_email_sync, subject, body)
    wa_status, wa_detail = await asyncio.to_thread(_send_whatsapp_sync, body)

    # Browser notification via WebSocket
    await event_bus.broadcast({
        "type": "alert",
        "data": {"incident_id": incident_id, "threat_level": threat_level, "summary": summary},
    })

    return [
        {"channel": "email", "status": email_status, "detail": email_detail},
        {"channel": "whatsapp", "status": wa_status, "detail": wa_detail},
        {"channel": "browser", "status": "sent", "detail": f"{event_bus.client_count} client(s)"},
    ]
