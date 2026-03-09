import time
import threading
from NFC_Reader import NFC_Reader
from db_manager import get_card, record_entry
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

def record_and_sync(card_id):
    """
    Thread 2 (C):
    C. บันทึกด่านที่เข้าลงในเครื่อง NFC Reader และส่งข้อมูลไปยังฐานข้อมูลกลาง
    """
    print(f"[Thread 2] กำลังบันทึกข้อมูลการเข้าที่ด่าน {STATION_NAME} สำหรับบัตร {card_id}...")
    record_entry(card_id, STATION_NAME)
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
    except Exception as e:
        print("ไม่สามารถเชื่อมต่อเครื่องอ่าน NFC ได้ ระบบจะใช้การป้อนข้อมูลจำลองแทน")
        reader = None

    print("\n[ระบบ] พร้อมทำงาน กรุณาแตะบัตรที่เครื่องอ่าน NFC...")
    waiting_printed = False

    while True:
        try:
            if reader:
                card_id = reader.read_uid()
                
                # If no card is detected, SCardTransmit returns empty string ""
                if not card_id:
                    if not waiting_printed:
                        # Optional: Print waiting only once to avoid console spam
                        waiting_printed = True
                    time.sleep(0.5)
                    continue
            else:
                card_id = input("\n[จำลองการแตะบัตร] กรอก UID ของบัตร (หรือพิมพ์ 'q' เพื่อออก): ").strip()
                if card_id.lower() == 'q':
                    break
            
            if not card_id:
                time.sleep(1)
                continue
                
            print(f"\n--- ตรวจพบบัตร: {card_id} ---")
            
            # Start Thread 1 (Check balance & Open Gate)
            t1 = threading.Thread(target=check_balance_and_open_gate, args=(card_id,))
            
            # Start Thread 2 (Record entry & Sync to FTP)
            t2 = threading.Thread(target=record_and_sync, args=(card_id,))
            
            # Run threads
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
