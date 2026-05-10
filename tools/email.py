from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage


class EmailNotConfigured(RuntimeError):
    pass


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise EmailNotConfigured(f"{name} is not configured.")
    return value


def build_message(recipient: str, subject: str, body: str, attachment_text: str | None = None) -> EmailMessage:
    sender = _required_env("SMTP_FROM")
    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    if attachment_text:
        message.add_attachment(
            attachment_text,
            subtype="markdown",
            filename="teaching_package.md",
        )
    return message


def send_email(recipient: str, subject: str, body: str, attachment_text: str | None = None) -> None:
    host = _required_env("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    username = _required_env("SMTP_USERNAME")
    password = _required_env("SMTP_PASSWORD")
    message = build_message(recipient, subject, body, attachment_text)

    with smtplib.SMTP(host, port, timeout=20) as smtp:
        smtp.starttls()
        smtp.login(username, password)
        smtp.send_message(message)
