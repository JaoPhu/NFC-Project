import time
import threading
from NFC_Reader import NFC_Reader
from db_manager import get_card, register_card, topup_card
from ftp_manager import update_local_db_from_central, sync_with_central
from email_manager import generate_otp, send_otp

def background_ftp_sync(interval=300):
    """
    Background Thread:
    ทำการส่งข้อมูลของการเติมเงิน หรือ ยอดเงินคงเหลือ หรือสถานะการเข้า-ออก ด่าน ไป update
    ข้อมูลใน NFC Reader แต่ละด่าน โดยส่งเฉพาะข้อมูลที่มีการ update ผ่าน FTP server ทุก ๆ X วินาที
    """
    print(f"\n[FTP Sync Thread] เริ่มการซิงค์ข้อมูลพื้นหลังทุกๆ {interval} วินาที")
    while True:
        time.sleep(interval)
        print("\n-------------------------------------------------")
        print(f"[FTP Sync Thread] กำลังรัน FTP ซิงค์ตามกำหนดเวลา {interval} วินาที...")
        sync_with_central()
        print("-------------------------------------------------\n")

def handle_card(card_id):
    print(f"\n--- ตรวจพบบัตร: {card_id} ---")
    card = get_card(card_id)
    
    # Check registration
    if not card or not card.get('is_registered'):
        print("[ระบบ] บัตรใบนี้ยังไม่เคยถูกลงทะเบียน")
        print("[ระบบ] กรุณาลงทะเบียนโดยใช้อีเมล์")
        
        email = input("กรอกอีเมลของคุณ: ").strip()
        if not email:
            print("[ระบบ] อีเมลไม่ถูกต้อง ยกเลิกการลงทะเบียน")
            return
            
        otp = generate_otp()
        print("[ระบบ] กำลังส่งรหัส OTP ไปยังอีเมลของคุณ...")
        if not send_otp(email, otp):
             print("[ระบบ] ไม่สามารถส่ง OTP ได้ ยกเลิกการลงทะเบียน")
             return
             
        # Verification loop
        for _ in range(3):
            user_otp = input("กรอกรหัส OTP 6 หลักที่ได้รับในอีเมล: ").strip()
            if user_otp == otp:
                # Registration successful
                print("[ระบบ] ✅ ยืนยัน OTP สำเร็จ กำลังลงทะเบียนบัตร...")
                register_card(card_id, email)
                
                # Fetch fresh card data
                card = get_card(card_id)
                break
            else:
                print("[ระบบ] ❌ รหัส OTP ไม่ถูกต้อง")
        else:
            print("[ระบบ] ใส่รหัสผิดพลาดเกินกำหนด กำลังยกเลิกการลงทะเบียน")
            return

    # Top-up process
    print(f"\n[ระบบ] บัตรลงทะเบียนแล้ว Email: {card['email']}")
    print(f"[ระบบ] ยอดเงินคงเหลือปัจจุบัน: {card['balance']:.2f} บาท")
    
    topup_input = input("ระบุจำนวนเงินที่ต้องการเติม (หรือพิมพ์ 0 เพื่อข้าม): ").strip()
    try:
        amount = float(topup_input)
    except ValueError:
        amount = 0.0
        
    if amount > 0:
        print(f"[ระบบ] กำลังเติมเงิน {amount:.2f} บาท...")
        topup_card(card_id, amount)
        print(f"[ระบบ] เติมเงินสำเร็จ ยอดรวมใหม่: {card['balance'] + amount:.2f} บาท")
        
        # Trigger an immediate FTP sync after topup as a best practice, but 
        # assignment specifically says "sync via FTP every 5 minutes." 
        # So we leave the unsynced flag in local DB, and the background thread will handle it.
        # Although calling sync_with_central() manually is nice, we will rely on the requirement thread.

def main():
    print("-------------------------------------------------")
    print("       ระบบทางด่วน - จุดบริการ 7-Eleven       ")
    print("-------------------------------------------------")
    
    # Start the 2-minute (120 seconds) FTP background thread
    sync_thread = threading.Thread(target=background_ftp_sync, args=(120,), daemon=True)
    sync_thread.start()
    
    # Download latest initially so we have the right start state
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

    print("\n[ระบบ] พร้อมทำงาน กรุณาแตะบัตรที่เครื่องอ่าน NFC ที่รอรับบริการหน้าเคาท์เตอร์ 7-Eleven...")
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
                reader_id = "MOCK_READER_711"
            
            if not card_id:
                time.sleep(1)
                continue
                
            # Process Registration and Top-up
            print(f"(Counter ID: {reader_id})")
            handle_card(card_id)
            
            time.sleep(3)
            
            # Reset the printing flag for the next cycle
            waiting_printed = False
            print("\n[ระบบ] พร้อมรับการแตะบัตรใบถัดไป...")
            
        except KeyboardInterrupt:
            print("\nปิดระบบ 7-Eleven")
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()
