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

def download_file_from_ftp(filename):
    try:
        ftp = ftplib.FTP()
        ftp.connect(FTP_HOST, FTP_PORT, timeout=10)
        ftp.login(FTP_USER, FTP_PASS)
        ftp.set_pasv(False)
        try:
            ftp.cwd(FTP_USER)
        except:
            pass
            
        local_path = os.path.join(SYNC_DIR, filename)
        with open(local_path, 'wb') as f:
            ftp.retrbinary(f'RETR {filename}', f.write)
        
        ftp.quit()
        return local_path
    except Exception:
        return None

def upload_file_to_ftp(local_path, remote_filename):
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
            ftp.storbinary(f'STOR {remote_filename}', f)
        
        ftp.quit()
        return True
    except Exception:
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

    # 3. Handle Travel Logs
    travel_json_path = download_file_from_ftp('travel_logs.json')
    if travel_json_path and os.path.exists(travel_json_path):
        with open(travel_json_path, 'r') as f:
            travel_data = json.load(f)
    else:
        travel_data = []

    # Use a dictionary to merge logs by ID to prevent duplicates
    # Since IDs are local auto-increments, we use a combination of (card_id, entry_time) 
    # as a "natural" key if ID collisions are possible across different readers.
    # However, for now, we'll stick to ID merging as requested for the single-machine test.
    travel_dict = {log['id']: log for log in travel_data if 'id' in log}

    if unsynced['travel_logs']:
        for log in unsynced['travel_logs']:
            # Replace or Add
            if log['id'] in travel_dict:
                print(f"[Sync] อัปเดตข้อมูลเดิม ID: {log['id']} (สถานะ: {log['status']})")
            else:
                print(f"[Sync] เพิ่มข้อมูลใหม่ ID: {log['id']}")
            travel_dict[log['id']] = log
        has_changes = True
    
    travel_data = sorted(travel_dict.values(), key=lambda x: x['id'])
    
    # 4. Upload back to central if changes occurred
    if has_changes:
        # Sync Master Card Data
        updated_master_data = list(master_dict.values())
        sync_file = os.path.join(SYNC_DIR, 'card_master_sync.json')
        with open(sync_file, 'w') as f:
            json.dump(updated_master_data, f, indent=4)
        
        upload_file_to_ftp(sync_file, 'card_master.json')

        # Sync Travel Logs
        travel_sync_file = os.path.join(SYNC_DIR, 'travel_logs_sync.json')
        with open(travel_sync_file, 'w') as f:
            json.dump(travel_data, f, indent=4)
        
        if upload_file_to_ftp(travel_sync_file, 'travel_logs.json'):
            mark_synced()
            print("Successfully synced all data with Central DB.")
        else:
            print("Failed to upload synced data.")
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
            if upload_file_to_ftp('card_master.json', 'card_master.json'):
                print("Seeded FTP with initial local card_master.json.")
            local_master_path = 'card_master.json'
        else:
            print("No local card_master.json found to seed.")
            return

    # Sync Cards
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
    
    # Sync Travel Logs
    travel_json_path = download_file_from_ftp('travel_logs.json')
    if travel_json_path and os.path.exists(travel_json_path):
        with open(travel_json_path, 'r') as f:
            travel_data = json.load(f)
        for log in travel_data:
            c.execute('''
                INSERT INTO travel_logs (id, card_id, entry_station, entry_reader_id, entry_time, exit_station, exit_reader_id, exit_time, fee, status, synced)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(id) DO UPDATE SET
                exit_station=excluded.exit_station, exit_reader_id=excluded.exit_reader_id, exit_time=excluded.exit_time, 
                fee=excluded.fee, status=excluded.status, synced=1
            ''', (
                log['id'], log['card_id'], log['entry_station'], log.get('entry_reader_id'), log['entry_time'],
                log.get('exit_station'), log.get('exit_reader_id'), log.get('exit_time'), log.get('fee', 0), log['status']
            ))

    conn.commit()
    conn.close()
    print("Updated local database with Central DB items (Cards & Travel Logs).")
