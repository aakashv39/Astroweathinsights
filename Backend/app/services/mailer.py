"""Outgoing email over SMTP (same account as the Laravel backend's MAIL_* settings)."""

from __future__ import annotations

import asyncio
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from app.core import config


class MailNotConfiguredError(RuntimeError):
    pass


def _send_sync(msg: EmailMessage) -> None:
    if not (config.SMTP_HOST and config.SMTP_FROM):
        raise MailNotConfiguredError("SMTP_HOST / SMTP_FROM are not set (see Backend/.env.example)")
    ctx = ssl.create_default_context()
    if config.SMTP_ENCRYPTION == "ssl":
        server = smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, context=ctx, timeout=30)
    else:
        server = smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30)
    with server:
        if config.SMTP_ENCRYPTION == "tls":
            server.starttls(context=ctx)
        if config.SMTP_USER:
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
        server.send_message(msg)


async def send_email(to: str, subject: str, text: str, html: str | None = None,
                     attachment: Path | None = None, attachment_name: str | None = None) -> None:
    msg = EmailMessage()
    msg["From"] = formataddr((config.SMTP_FROM_NAME, config.SMTP_FROM))
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    if attachment:
        data = Path(attachment).read_bytes()
        msg.add_attachment(data, maintype="application", subtype="pdf",
                           filename=attachment_name or Path(attachment).name)
    await asyncio.to_thread(_send_sync, msg)
