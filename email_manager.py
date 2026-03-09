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
    # Plain-text version for older email clients
    text_content = f"Your Tollway NFC Registration OTP is: {otp_code}\n\nPlease enter this code at the 7-Eleven Terminal."
    msg.set_content(text_content)

    # Professional HTML version with Black-Green theme
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #121212; color: #e0e0e0; margin: 0; padding: 20px; }}
            .container {{ max-width: 500px; margin: 0 auto; background-color: #1e1e1e; border: 1px solid #333; border-radius: 12px; overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.5); }}
            .header {{ background-color: #000000; padding: 30px; text-align: center; border-bottom: 2px solid #00ff41; }}
            .header h1 {{ color: #00ff41; margin: 0; font-size: 24px; letter-spacing: 2px; text-transform: uppercase; }}
            .content {{ padding: 40px; text-align: center; }}
            .otp-label {{ font-size: 14px; color: #888; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 10px; }}
            .otp-code {{ font-size: 48px; font-weight: bold; color: #00ff41; margin: 20px 0; letter-spacing: 10px; text-shadow: 0 0 10px rgba(0,255,65,0.3); }}
            .footer {{ background-color: #181818; padding: 20px; text-align: center; font-size: 12px; color: #555; border-top: 1px solid #222; }}
            p {{ line-height: 1.6; color: #bbb; }}
            .warning {{ border-left: 3px solid #ffcc00; background: #2a2a00; padding: 10px; font-size: 13px; text-align: left; margin-top: 20px; color: #ffcc00; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>TOLLWAY NFC</h1>
            </div>
            <div class="content">
                <div class="otp-label">Verification Code</div>
                <div class="otp-code">{otp_code}</div>
                <p>Please enter this One-Time Password (OTP) at the 7-Eleven terminal to finalize your card registration.</p>
                <div class="warning">
                    This code will expire shortly. If you did not request this, please ignore this email.
                </div>
            </div>
            <div class="footer">
                &copy; 2026 Tollway NFC System Management. All rights reserved.
            </div>
        </div>
    </body>
    </html>
    """
    msg.add_alternative(html_content, subtype='html')
    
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
        print(f"[EmailManager] ✅ Professional OTP Email successfully sent to {recipient_email}.")
        return True
    except Exception as e:
        print(f"[EmailManager] ❌ Failed to send OTP email: {e}")
        return False
