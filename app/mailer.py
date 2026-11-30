import smtplib
from email.message import EmailMessage

from app.config import settings


def send_mail(subject: str, body: str):
    # build the email message
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.sender_mail
    msg["To"] = settings.receiver_mail
    msg.set_content(body)

    # open an SSL connection to Gmail's SMTP server (port 465 = implicit TLS)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
        # authenticate with the sender's Gmail address + app password
        server.login(settings.sender_mail, settings.sender_mail_pass)
        # send the message
        server.send_message(msg)
