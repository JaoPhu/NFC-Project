import time
import threading
from NFC_Reader import NFC_Reader
from db_manager import get_card, get_active_transit, deduct_balance, record_exit
from ftp_manager import update_local_db_from_central, sync_with_central

STATION_NAME = "Station B (Exit)"

def calculate_fee(entry_station, exit_station):
    """
    Dummy fee calculation (A). 
    Base rate 40, plus pseudo-random distance cost based on string lengths.
    """
    base_rate = 40
    distance_cost = abs(len(exit_station) - len(entry_station)) * 10
    fee = base_rate + distance_cost
    return float(fee)

def check_and_open_gate(card_id, transit_log):
    """
    Thread 1 (A, B):
    A. เมื่อได้ข้อมูล Card ID ให้ทำการตรวจสอบว่าเข้ามาที่ด่านใดแล้วทำการคำนวณเงินค่าทางด่วน
    B. ส่งสัญญาณไปเปิดไม้กั้น
    """
    print(f"[Thread 1] กำลังตรวจสอบข้อมูลการเข้าของบัตร {card_id}...")
    
    if not transit_log:
        print("[Thread 1] เกิดข้อผิดพลาด: ไม่พบข้อมูลการเข้าสู่ระบบ! (คุณยังไม่ได้แตะบัตรที่ด่านขาเข้า)")
        print("[Thread 1] ❌ ไม้กั้นยังคง ปิด อยู่\n")
        return None
        
    entry_station = transit_log['entry_station']
    fee = calculate_fee(entry_station, STATION_NAME)
    
    print(f"[Thread 1] ด่านที่เข้า: {entry_station}")
    print(f"[Thread 1] ด่านที่ออก: {STATION_NAME}")
    print(f"[Thread 1] ค่าทางด่วนที่คำนวณได้: {fee:.2f} บาท")
    print("[Thread 1] 🟢 สัญญาณ: เปิดไม้กั้น\n")
    
    return fee

def process_payment_and_sync(card_id, transit_log, fee, reader_id):
    """
    Thread 2 (C, D):
    C. ทำการหักยอดค่าทางด่วนออกจากยอดเงินคงเหลือ
    D. บันทึกด่านที่ออก ยอดเงินที่ใช้ ลงในเครื่อง NFC Reader และส่งข้อมูลไปยังฐานข้อมูลกลาง
    """
    if not transit_log or fee is None:
        print("[Thread 2] ข้อมูลการเดินทางไม่ครบถ้วน ยกเลิกการหักเงินและซิงก์ข้อมูล")
        return
        
    print(f"[Thread 2] กำลังดำเนินการตัดเงินสำหรับบัตร {card_id} (Reader: {reader_id})...")
    
    # C. Deduct balance
    deduct_balance(card_id, fee)
    
    # Get updated balance to display
    updated_card = get_card(card_id)
    new_balance = updated_card['balance'] if updated_card else 0.0
    
    print(f"[Thread 2] หักเงินไป {fee:.2f} บาท (ยอดคงเหลือปัจจุบัน: {new_balance:.2f} บาท)")
    
    # D. Record locally and push to Central DB
    print(f"[Thread 2] กำลังบันทึกข้อมูลการออกลงฐานข้อมูล Local...")
    record_exit(transit_log['id'], STATION_NAME, fee, reader_id)
    
    print("[Thread 2] กำลังซิงค์ข้อมูลใหม่ไปยัง FTP Server...")
    sync_with_central()
    print("[Thread 2] ซิงค์ข้อมูลสำเร็จ\n")

def main():
    print("-------------------------------------------------")
    print(f"       ระบบทางด่วน (ขาออก) - {STATION_NAME}       ")
    print("-------------------------------------------------")
    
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
    except Exception:
        print("เกิดข้อผิดพลาดในการเชื่อมต่อเครื่องอ่าน NFC ระบบจะใช้การป้อนข้อมูลจำลองแทน")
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
                reader_id = "MOCK_READER_EXIT"
            
            if not card_id:
                time.sleep(1)
                continue
                
            print(f"\n--- ตรวจพบบัตร: {card_id} ---")
            
            # Since threads might need shared data (like Transit Log and Fee), 
            # we fetch transit data beforehand or pass it. 
            transit_log = get_active_transit(card_id)
            
            # Use threading event/results, or simply calculate fee locally before threading 
            # to keep true multithreading cleanly decoupled:
            # For simplicity in this dummy simulation, we will calculate fee in Thread 1, 
            # but Thread 2 needs it. To strictly follow the "Separate Threads" rule without 
            # race conditions, we'll calculate the fee first, OR pass the computed result.
            
            # To cleanly follow the Prompt: "A,B are one thread. C,D are another thread."
            # We will use a shared dictionary to pass the 'fee' from T1 to T2, 
            # and a threading.Event to tell T2 when T1 is done calculating it.
            
            shared_data = {'fee': None}
            event_fee_calculated = threading.Event()
            
            def t1_worker():
                shared_data['fee'] = check_and_open_gate(card_id, transit_log)
                event_fee_calculated.set()
                
            def t2_worker():
                # Wait for T1 to calculate the fee (A) before we can deduct (C)
                event_fee_calculated.wait()
                process_payment_and_sync(card_id, transit_log, shared_data['fee'], reader_id)
            
            t1 = threading.Thread(target=t1_worker)
            t2 = threading.Thread(target=t2_worker)
            
            t1.start()
            t2.start()
            
            t1.join()
            t2.join()
            
            time.sleep(3)
            
            # Reset the printing flag for the next cycle
            waiting_printed = False
            print("\n[ระบบ] พร้อมรับการแตะบัตรใบถัดไป...")
            
        except KeyboardInterrupt:
            print("\nปิดระบบทางด่วน (ขาออก)")
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()
