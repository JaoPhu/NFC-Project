import time
import threading
from NFC_Reader import NFC_Reader
from db_manager import get_card, record_entry, get_active_transit
from ftp_manager import update_local_db_from_central, sync_with_central

# Assuming station name for this entry gate
STATION_NAME = "Station A (Entry)"

def check_balance_and_open_gate(card_id):
    """
    Thread 1 (A, B): 
    A. หากมียอดเงินคงเหลือไม่ถึง 200 ให้แสดงผลว่ายอดเงินไม่พอ และไม่ส่งสัญญาณไปเปิดไม้กั้น
    B. หากมียอดเงินคงเหลือ 200 ขึ้นไป ให้แสดงยอดเงินคงเหลือที่หน้าจอ รวมทั้งส่งสัญญาณไปเปิดไม้กั้น
    """
    print(f"[Thread 1] กำลังตรวจสอบยอดเงินของบัตร {card_id}...")
    
    # Extra Check: Is the card already in transit?
    active = get_active_transit(card_id)
    if active:
        print(f"[Thread 1] บัตรนี้มีการแตะเข้าที่ด่าน {active['entry_station']} ค้างอยู่!")
        print("[Thread 1] กรุณาแตะบัตรที่ด่านขาออกก่อนเข้าใหม่")
        print("[Thread 1] ❌ ไม้กั้นยังคง ปิด อยู่\n")
        return False

    card = get_card(card_id)
    
    if not card:
        print("[Thread 1] ไม่พบบัตรใบนี้ในระบบ! กรุณาลงทะเบียนที่ 7-Eleven")
        print("[Thread 1] ❌ ไม้กั้นยังคง ปิด อยู่\n")
        return False
        
    balance = card['balance']
    
    if balance < 200:
        print(f"[Thread 1] ยอดเงินไม่พอ (ยอดปัจจุบัน: {balance:.2f} บาท)")
        print("[Thread 1] ❌ ไม้กั้นยังคง ปิด อยู่\n")
        return False
    else:
        print(f"[Thread 1] ยอดเงินคงเหลือ: {balance:.2f} บาท")
        print("[Thread 1] 🟢 สัญญาณ: เปิดไม้กั้น\n")
        return True

def record_and_sync(card_id, reader_id):
    """
    Thread 2 (C):
    C. บันทึกด่านที่เข้าลงในเครื่อง NFC Reader และส่งข้อมูลไปยังฐานข้อมูลกลาง
    """
    print(f"[Thread 2] กำลังบันทึกข้อมูลการเข้าที่ด่าน {STATION_NAME} (Reader: {reader_id})...")
    record_entry(card_id, STATION_NAME, reader_id)
    print("[Thread 2] บันทึกข้อมูลลงฐานข้อมูล Local สำเร็จ")
    
    # Push/Sync data to FTP Central Database
    print("[Thread 2] กำลังซิงค์ข้อมูลใหม่ไปยัง FTP Server...")
    sync_with_central()
    print("[Thread 2] ซิงค์ข้อมูลสำเร็จ\n")

def main():
    print("-------------------------------------------------")
    print(f"       ระบบทางด่วน (ขาเข้า) - {STATION_NAME}       ")
    print("-------------------------------------------------")
    
    # 1. First, pull the latest data from the central FTP server
    print("เริ่มต้นระบบ: กำลังดาวน์โหลดฐานข้อมูลกลางล่าสุด...")
    update_local_db_from_central()
    print("พร้อมใช้งาน.\n")
    
    try:
        reader = NFC_Reader()
        if not reader.is_ready():
            print("ไม่พบเครื่องอ่าน NFC ระบบจะใช้การป้อนข้อมูลจำลองแทน")
            reader = None
        else:
            print(f"เชื่อมต่อเครื่องอ่าน NFC สำเร็จ: {reader.reader}")
    except Exception as e:
        print(f"เกิดข้อผิดพลาดในการเชื่อมต่อเครื่องอ่าน NFC: {e}")
        reader = None

    print("\n[ระบบ] พร้อมทำงาน กรุณาแตะบัตรที่เครื่องอ่าน NFC...")
    waiting_printed = False

    while True:
        try:
            if reader:
                if not waiting_printed:
                    print("[NFC] กำลังรอการแตะบัตร...", end='\r')
                    waiting_printed = True
                
                card_id = reader.read_uid()
                
                if not card_id:
                    time.sleep(0.2)
                    continue
                
                # Clear the waiting line
                print(" " * 40, end='\r')
                reader_id = reader.reader_name
            else:
                card_id = input("\n[จำลองการแตะบัตร] กรอก UID ของบัตร (หรือพิมพ์ 'q' เพื่อออก): ").strip()
                if card_id.lower() == 'q':
                    break
                reader_id = "MOCK_READER_ENTRY"
            
            if not card_id:
                time.sleep(1)
                continue
                
            print(f"\n--- ตรวจพบบัตร: {card_id} ---")
            
            # Shared data for synchronization
            shared_data = {'can_proceed': False}
            event_validation_done = threading.Event()

            def t1_worker():
                shared_data['can_proceed'] = check_balance_and_open_gate(card_id)
                event_validation_done.set()
                
            def t2_worker():
                # Wait for validation (Thread 1) to finish
                event_validation_done.wait()
                if shared_data['can_proceed']:
                    record_and_sync(card_id, reader_id)
                else:
                    print("[Thread 2] ⛔ ข้ามการบันทึกข้อมูลเนื่องจากบัตรไม่ผ่านการตรวจสอบ")
            
            # Start Threads
            t1 = threading.Thread(target=t1_worker)
            t2 = threading.Thread(target=t2_worker)
            
            t1.start()
            t2.start()
            
            # Wait for them to finish before taking the next card to keep console clean
            t1.join()
            t2.join()
            
            # Avoid rapid repeated reads from the same tap
            time.sleep(3)
            
            # Reset the printing flag for the next cycle
            waiting_printed = False
            print("\n[ระบบ] พร้อมรับการแตะบัตรใบถัดไป...")
            
        except KeyboardInterrupt:
            print("\nปิดระบบทางด่วน (ขาเข้า)")
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()
