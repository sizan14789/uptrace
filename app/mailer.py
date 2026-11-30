import smtplib
from email.message import EmailMessage

from app.config import settings


def send_mail(subject: str, body: str):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.sender_mail
    msg["To"] = settings.receiver_mail
    msg.set_content(body)

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(settings.sender_mail, settings.sender_mail_pass)
        server.send_message(msg)
