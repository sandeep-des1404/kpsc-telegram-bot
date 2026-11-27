"""Email the daily YouTube community-post kit via Gmail SMTP."""
import smtplib
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from . import config


def send_draft(subject, body, images=None):
    """images: list of (path, attachment_name) tuples."""
    if not all([config.SMTP_USER, config.SMTP_PASS, config.MAIL_TO]):
        print("[mail] SMTP not configured, body was:\n" + body)
        return False
    msg = MIMEMultipart()
    msg["From"] = config.SMTP_USER
    msg["To"] = config.MAIL_TO
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))
    for path, name in (images or []):
        with open(path, "rb") as f:
            msg.attach(MIMEImage(f.read(), name=name))
    with smtplib.SMTP("smtp.gmail.com", 587) as s:
        s.starttls()
        s.login(config.SMTP_USER, config.SMTP_PASS)
        s.send_message(msg)
    print(f"[mail] sent to {config.MAIL_TO}")
    return True
