import smtplib
from email.message import EmailMessage
from core.config import settings
from logs.logger import logger

class EmailSender:
    def __init__(self):
        self.email_address = settings.get("EMAIL_ADDRESS", "")
        self.email_password = settings.get("EMAIL_APP_PASSWORD", "")
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 465

    def send_email(self, to_email: str, subject: str, body: str):
        """Sends an email using Gmail SMTP via SSL."""
        if not self.email_address or not self.email_password:
            return "Email credentials not found in .env file."
            
        try:
            msg = EmailMessage()
            msg['Subject'] = subject
            msg['From'] = self.email_address
            msg['To'] = to_email
            msg.set_content(body)

            with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port) as smtp:
                smtp.login(self.email_address, self.email_password)
                smtp.send_message(msg)

            logger.info(f"[Email] Sent email to {to_email}")
            return f"Email sent successfully to {to_email}"
        except Exception as e:
            logger.error(f"[Email] Failed to send email: {e}")
            return f"Error sending email: {e}"

email_sender = EmailSender()
