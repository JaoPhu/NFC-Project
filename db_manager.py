import sqlite3
import os
from config import LOCAL_DB_PATH

def get_connection():
    return sqlite3.connect(LOCAL_DB_PATH)

def init_db():
    conn = get_connection()
    c = conn.cursor()
    # Table to store card information
    c.execute('''
        CREATE TABLE IF NOT EXISTS cards (
            card_id TEXT PRIMARY KEY,
            balance REAL DEFAULT 0,
            email TEXT DEFAULT NULL,
            is_registered INTEGER DEFAULT 0,
            synced INTEGER DEFAULT 0
        )
    ''')
    
    # Table to store entry and exit logs (transactions)
    c.execute('''
        CREATE TABLE IF NOT EXISTS travel_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            card_id TEXT,
            entry_station TEXT,
            entry_reader_id TEXT,
            entry_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            exit_station TEXT,
            exit_reader_id TEXT,
            exit_time DATETIME,
            fee REAL DEFAULT 0,
            status TEXT DEFAULT 'IN_TRANSIT', -- 'IN_TRANSIT' or 'COMPLETED'
            synced INTEGER DEFAULT 0
        )
    ''')

    # Table to store top-up transactions
    c.execute('''
        CREATE TABLE IF NOT EXISTS topup_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            card_id TEXT,
            amount REAL,
            topup_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            synced INTEGER DEFAULT 0
        )
    ''')

    conn.commit()

    # --- Migration: Add new columns if they don't exist ---
    try:
        c.execute("ALTER TABLE travel_logs ADD COLUMN entry_reader_id TEXT")
    except sqlite3.OperationalError:
        pass # Column already exists
    
    try:
        c.execute("ALTER TABLE travel_logs ADD COLUMN exit_reader_id TEXT")
    except sqlite3.OperationalError:
        pass # Column already exists

    conn.commit()
    conn.close()

# ---- Card Operations ----
def get_card(card_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM cards WHERE card_id = ?', (card_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return {'card_id': row[0], 'balance': row[1], 'email': row[2], 'is_registered': row[3]}
    return None

def register_card(card_id, email):
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        INSERT INTO cards (card_id, balance, email, is_registered) 
        VALUES (?, 0, ?, 1)
        ON CONFLICT(card_id) DO UPDATE SET email=?, is_registered=1, synced=0
    ''', (card_id, email, email))
    conn.commit()
    conn.close()

def topup_card(card_id, amount):
    conn = get_connection()
    c = conn.cursor()
    # Ensure card exists
    card = get_card(card_id)
    if not card:
        c.execute('INSERT INTO cards (card_id, balance) VALUES (?, 0)', (card_id,))
    
    c.execute('UPDATE cards SET balance = balance + ?, synced=0 WHERE card_id = ?', (amount, card_id))
    c.execute('INSERT INTO topup_logs (card_id, amount) VALUES (?, ?)', (card_id, amount))
    conn.commit()
    conn.close()

def deduct_balance(card_id, amount):
    conn = get_connection()
    c = conn.cursor()
    c.execute('UPDATE cards SET balance = balance - ?, synced=0 WHERE card_id = ?', (amount, card_id))
    conn.commit()
    conn.close()

# ---- Travel Operations ----
def record_entry(card_id, station, reader_id="Unknown"):
    conn = get_connection()
    c = conn.cursor()
    # Check if there is an unresolved transit block
    c.execute("UPDATE travel_logs SET status='CANCELLED', synced=0 WHERE card_id=? AND status='IN_TRANSIT'", (card_id,))
    
    c.execute('''
        INSERT INTO travel_logs (card_id, entry_station, entry_reader_id) 
        VALUES (?, ?, ?)
    ''', (card_id, station, reader_id))
    conn.commit()
    conn.close()

def get_active_transit(card_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM travel_logs WHERE card_id = ? AND status = 'IN_TRANSIT' ORDER BY id DESC LIMIT 1", (card_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return {
            'id': row[0], 
            'card_id': row[1], 
            'entry_station': row[2], 
            'entry_reader_id': row[3],
            'entry_time': row[4]
        }
    return None

def record_exit(log_id, exit_station, fee, reader_id="Unknown"):
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        UPDATE travel_logs 
        SET exit_station = ?, exit_reader_id = ?, exit_time = CURRENT_TIMESTAMP, fee = ?, status = 'COMPLETED', synced = 0 
        WHERE id = ?
    ''', (exit_station, reader_id, fee, log_id))
    conn.commit()
    conn.close()

# ---- Sync Operations ----
def get_unsynced_data():
    conn = get_connection()
    c = conn.cursor()
    data = {'cards': [], 'travel_logs': [], 'topup_logs': []}
    
    c.execute("SELECT card_id, balance, email, is_registered FROM cards WHERE synced = 0")
    data['cards'] = [{'card_id': r[0], 'balance': r[1], 'email': r[2], 'is_registered': r[3]} for r in c.fetchall()]
    
    c.execute("SELECT id, card_id, entry_station, entry_reader_id, entry_time, exit_station, exit_reader_id, exit_time, fee, status FROM travel_logs WHERE synced = 0")
    data['travel_logs'] = [{'id': r[0], 'card_id': r[1], 'entry_station': r[2], 'entry_reader_id': r[3], 'entry_time': r[4], 'exit_station': r[5], 'exit_reader_id': r[6], 'exit_time': r[7], 'fee': r[8], 'status': r[9]} for r in c.fetchall()]
    
    c.execute("SELECT id, card_id, amount, topup_time FROM topup_logs WHERE synced = 0")
    data['topup_logs'] = [{'id': r[0], 'card_id': r[1], 'amount': r[2], 'topup_time': r[3]} for r in c.fetchall()]
    
    conn.close()
    return data

def mark_synced():
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE cards SET synced = 1 WHERE synced = 0")
    c.execute("UPDATE travel_logs SET synced = 1 WHERE synced = 0")
    c.execute("UPDATE topup_logs SET synced = 1 WHERE synced = 0")
    conn.commit()
    conn.close()

# Initialize upon import
init_db()
