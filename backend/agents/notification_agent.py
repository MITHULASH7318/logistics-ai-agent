"""
Notification Agent — sends a real email automatically when an order is
marked delivered. Uses Gmail SMTP (free — no third-party service signup,
just your existing Gmail account + an "app password").

If EMAIL_SENDER / EMAIL_APP_PASSWORD / EMAIL_RECIPIENT aren't set, this
agent is skipped silently, same pattern as the coordinator agent.
"""

import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

EMAIL_SENDER = os.environ.get("EMAIL_SENDER")
EMAIL_APP_PASSWORD = os.environ.get("EMAIL_APP_PASSWORD")
EMAIL_RECIPIENT = os.environ.get("EMAIL_RECIPIENT")


def is_configured() -> bool:
    return bool(EMAIL_SENDER and EMAIL_APP_PASSWORD and EMAIL_RECIPIENT)


def send_delivery_email(order_id: str, driver_id: str) -> dict:
    if not is_configured():
        return {"sent": False, "reason": "email not configured"}

    subject = f"Delivered — Order {order_id}"
    body = (
        f"Order {order_id} has been delivered by driver {driver_id}.\n\n"
        f"This is an automated notification from the Logistics AI Agent."
    )
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECIPIENT

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=10) as server:
            server.starttls()
            server.login(EMAIL_SENDER, EMAIL_APP_PASSWORD)
            server.send_message(msg)
        return {"sent": True}
    except Exception as e:
        return {"sent": False, "reason": str(e)}
