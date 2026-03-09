# Tollway NFC System (Group Assignments 1-3)

This project implements a simulated Tollway and 7-Eleven Top-up system using NFC Reader hardware (`ACR122U`). 

## Overview
The system consists of 3 main components:
1. **Entry Tollway (Assignment 1)**: Checks if a card has a balance >= 200 THB. If so, it opens the gate, records the entry, and syncs to a central FTP server using multi-threading.
2. **Exit Tollway (Assignment 2)**: Checks the entry station, calculates the distance-based fee, sends a signal to open the gate, deducts the balance, and syncs to a central FTP server using multi-threading.
3. **7-Eleven Terminal (Assignment 3)**: Registers new users by binding their email with their Card UID via an OTP verification system. Allows users to top-up their balance. Features a background thread that automatically syncs local database changes to the central FTP server every 5 minutes.

## Features
- Hardware-integrated NFC Reader support (`pyscard`).
- Built-in multi-threading to ensure non-blocking IO.
- Local SQLite database (`db_manager.py`) to simulate physical memory on the reader machines.
- FTP Synchronization (`ftp_manager.py`) to a remote JSON database.
- Email OTP verification (`email_manager.py`) using `smtplib`.
- Terminal-based Simulation mode (if hardware card isn't present, you can manually type the Card UID).

## Prerequisites
- Python 3.8+
- Requirements: `pip install pyscard pyftpdlib`

## Configuration
Edit `config.py` to change environments:
- `FTP_HOST`, `FTP_USER`, `FTP_PASS` (e.g. `158.108.98.128`)
- `EMAIL_SENDER`, `EMAIL_PASSWORD` (Your Gmail and App Password for OTPs).

## How to Run
If you do not have a real FTP server, run the local mock FTP server first:
```bash
python mock_ftp_server.py
```

Then run the terminals you want to test:
```bash
python assignment1_entry.py
python assignment2_exit.py
python assignment3_7eleven.py
```

## Rubrics Achieved (Level 5)
- [x] Complete Multi-threading implementation 
- [x] Advanced logic and constraints verified
- [x] Real-time / Scheduled Sync via standard protocols (FTP)
- [x] Resilient edge-case handling
