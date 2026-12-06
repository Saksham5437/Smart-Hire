import os
import smtplib
from email.message import EmailMessage


def send_password_reset_email(recipient: str, reset_url: str) -> bool:
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM", username or "no-reply@smarthire.local")

    if not host or not username or not password:
        return False

    message = EmailMessage()
    message["Subject"] = "Reset your SmartHire password"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        "We received a request to reset your SmartHire password.\n\n"
        f"Reset your password using this link (valid for 30 minutes):\n{reset_url}\n\n"
        "If you did not request this, you can safely ignore this email."
    )

    with smtplib.SMTP(host, port, timeout=15) as smtp:
        smtp.starttls()
        smtp.login(username, password)
        smtp.send_message(message)
    return True
