import os

# -------- Database Configuration --------
# We will use a local SQLite database to simulate the NFC Reader's internal state.
LOCAL_DB_PATH = 'local_reader.db'
# We will use a separate SQLite database to simulate the "Central Database" on the FTP server
CENTRAL_DB_FILENAME = 'central.db'
# Directory where FTP synced files are stored locally before uploading
SYNC_DIR = 'sync_data'

# -------- FTP Configuration --------
# For testing locally, we'll run the mock FTP server on port 2121
FTP_HOST = '127.0.0.1'
FTP_PORT = 2121
FTP_USER = 'admin'
FTP_PASS = '1234'

# -------- Email Configuration (for OTP) --------
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

# Default placeholders
EMAIL_SENDER = "test_sender@example.com"
EMAIL_PASSWORD = "test_password"

# Load from .env if it exists
if os.path.exists('.env'):
    with open('.env', 'r') as f:
        for line in f:
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                if key == 'EMAIL_SENDER':
                    EMAIL_SENDER = value
                elif key == 'EMAIL_PASSWORD':
                    EMAIL_PASSWORD = value

# Ensure the sync directory exists
if not os.path.exists(SYNC_DIR):
    os.makedirs(SYNC_DIR)
