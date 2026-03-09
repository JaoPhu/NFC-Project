import smtplib
import random
from email.message import EmailMessage
from config import SMTP_SERVER, SMTP_PORT, EMAIL_SENDER, EMAIL_PASSWORD

def generate_otp():
    """Generate a 6-digit OTP."""
    return str(random.randint(100000, 999999))

def send_otp(recipient_email, otp_code):
    """
    Send an OTP code to the specified email address using SMTP.
    Requires EMAIL_SENDER and EMAIL_PASSWORD to be correctly configured in config.py.
    """
    if not EMAIL_SENDER or not EMAIL_PASSWORD or "test_sender" in EMAIL_SENDER:
        print(f"[EmailManager] ⚠️ STUB MODE: SMTP credentials not configured.")
        print(f"[EmailManager] Skipping actual email send. The OTP for {recipient_email} is: {otp_code}")
        return True

    msg = EmailMessage()
    msg.set_content(f"Your Tollway NFC Registration OTP is: {otp_code}\n\nPlease enter this code at the 7-Eleven Terminal.")
    msg['Subject'] = 'Tollway NFC OTP Verification'
    msg['From'] = EMAIL_SENDER
    msg['To'] = recipient_email

    try:
        print(f"[EmailManager] Connecting to SMTP server {SMTP_SERVER}...")
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_SENDER, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        print(f"[EmailManager] ✅ OTP successfully sent to {recipient_email}.")
        return True
    except Exception as e:
        print(f"[EmailManager] ❌ Failed to send OTP email: {e}")
        return False
