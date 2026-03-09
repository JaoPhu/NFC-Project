import json
import ftplib
import os
import socket
from config import FTP_HOST, FTP_PORT, FTP_USER, FTP_PASS, SYNC_DIR
from db_manager import get_unsynced_data, mark_synced, get_connection

# Set global socket timeout to prevent indefinite hangs in data connections (retrbinary/storbinary)
socket.setdefaulttimeout(10)

def download_central_db():
    try:
        ftp = ftplib.FTP()
        ftp.connect(FTP_HOST, FTP_PORT, timeout=10)
        ftp.login(FTP_USER, FTP_PASS)
        
        # Enforce active mode to avoid Windows firewall silent drops on PASV data ports
        ftp.set_pasv(False)
        
        # In case the university FTP requires navigation to the student's folder
        try:
            ftp.cwd(FTP_USER)
        except:
            pass
            
        local_path = os.path.join(SYNC_DIR, 'card_master.json')
        with open(local_path, 'wb') as f:
            ftp.retrbinary('RETR card_master.json', f.write)
        
        ftp.quit()
        return local_path
    except Exception as e:
        print(f"Error downloading from FTP: {e}")
        return None

def upload_central_db(local_path):
    try:
        ftp = ftplib.FTP()
        ftp.connect(FTP_HOST, FTP_PORT, timeout=10)
        ftp.login(FTP_USER, FTP_PASS)
        
        ftp.set_pasv(False)
        
        try:
            ftp.cwd(FTP_USER)
        except:
            pass
            
        with open(local_path, 'rb') as f:
            ftp.storbinary('STOR card_master.json', f)
        
        ftp.quit()
        return True
    except Exception as e:
        print(f"Error uploading to FTP: {e}")
        return False

def sync_with_central():
    # 1. Download current central database
    local_master_path = download_central_db()
    
    if not local_master_path or not os.path.exists(local_master_path):
        # If it doesn't exist on server, we might be the first.
        # Let's create an empty one or load from a local default if available.
        if os.path.exists('card_master.json'):
            master_data = json.load(open('card_master.json'))
        else:
            master_data = []
    else:
        with open(local_master_path, 'r') as f:
            master_data = json.load(f)
            
    # Convert list to dict for easier updating
    master_dict = {item['card_id']: item for item in master_data}
    
    # 2. Get local unsynced changes
    unsynced = get_unsynced_data()
    has_changes = False
    
    # Update balances and registration status from cards table
    for card in unsynced['cards']:
        cid = card['card_id']
        if cid in master_dict:
            master_dict[cid]['balance'] = card['balance']
            master_dict[cid]['is_registered'] = card['is_registered']
            if card['email']:
                master_dict[cid]['email'] = card['email']
        else:
            master_dict[cid] = {
                'card_id': card['card_id'],
                'balance': card['balance'],
                'email': card['email'],
                'is_registered': card['is_registered']
            }
        has_changes = True

    # Note: We are currently only syncing the card_master (balances/registration).
    # If the assignment requires Central DB to also hold log history, 
    # we would append unsynced['travel_logs'] and unsynced['topup_logs'] 
    # to separated json files on the FTP in a similar manner.
    if unsynced['travel_logs'] or unsynced['topup_logs']:
        has_changes = True # We ack changes exist, even if logs aren't in this specific JSON

    # 3. Upload back to central if changes occurred
    if has_changes:
        updated_master_data = list(master_dict.values())
        sync_file = os.path.join(SYNC_DIR, 'card_master_sync.json')
        with open(sync_file, 'w') as f:
            json.dump(updated_master_data, f, indent=4)
        
        if upload_central_db(sync_file):
            mark_synced()
            print("Successfully synced with Central DB.")
        else:
            print("Failed to upload synced Central DB.")
    else:
        print("No local changes to sync.")
        
    return master_dict

def update_local_db_from_central():
    # Helper to populate/update the local SQLite DB from the downloaded JSON
    local_master_path = download_central_db()
    
    # If the file hasn't been uploaded to the FTP server yet, fallback to the local seed file
    if not local_master_path or not os.path.exists(local_master_path):
        print("Central DB not found on FTP. Attempting to seed from local card_master.json...")
        if os.path.exists('card_master.json'):
            if upload_central_db('card_master.json'):
                print("Seeded FTP with initial local card_master.json.")
            local_master_path = 'card_master.json'
        else:
            print("No local card_master.json found to seed.")
            return

    with open(local_master_path, 'r') as f:
        master_data = json.load(f)
            
        conn = get_connection()
        c = conn.cursor()
        for item in master_data:
            c.execute('''
                INSERT INTO cards (card_id, balance, email, is_registered, synced) 
                VALUES (?, ?, ?, ?, 1)
                ON CONFLICT(card_id) DO UPDATE SET 
                balance=?, email=?, is_registered=?, synced=1
            ''', (
                item['card_id'], item['balance'], item.get('email'), item.get('is_registered', 0),
                item['balance'], item.get('email'), item.get('is_registered', 0)
            ))
        conn.commit()
        conn.close()
        print("Updated local database with Central DB items.")
