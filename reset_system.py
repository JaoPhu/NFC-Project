import os
import shutil
import sqlite3

def reset_system():
    print("-------------------------------------------------")
    print("       ระบบรีเซตข้อมูล (System Reset)       ")
    print("-------------------------------------------------")
    
    # 1. ลบฐานข้อมูล Local (SQLite)
    db_file = "local_reader.db"
    seed_file = "card_master.json"
    
    for f in [db_file, seed_file]:
        if os.path.exists(f):
            try:
                os.remove(f)
                print(f"[SUCCESS] ลบไฟล์ {f} เรียบร้อยแล้ว")
            except Exception as e:
                print(f"[ERROR] ไม่สามารถลบไฟล์ {f} ได้: {e}")
        else:
            print(f"[INFO] ไม่พบไฟล์ {f} (ระบบสะอาดอยู่แล้ว)")

    # 2. ล้างข้อมูลในโฟลเดอร์กลาง (Central FTP Storage)
    central_dir = "central_ftp_storage"
    if os.path.exists(central_dir):
        try:
            for filename in os.listdir(central_dir):
                file_path = os.path.join(central_dir, filename)
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            print(f"[SUCCESS] ล้างข้อมูลในโฟลเดอร์ {central_dir} เรียบร้อยแล้ว")
        except Exception as e:
            print(f"[ERROR] มีข้อผิดพลาดในการล้างโฟลเดอร์ {central_dir}: {e}")
    else:
        os.makedirs(central_dir)
        print(f"[INFO] สร้างโฟลเดอร์ {central_dir} ใหม่")

    # 3. ล้างข้อมูลในโฟลเดอร์ Sync Data
    sync_dir = "sync_data"
    if os.path.exists(sync_dir):
        try:
            for filename in os.listdir(sync_dir):
                file_path = os.path.join(sync_dir, filename)
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            print(f"[SUCCESS] ล้างข้อมูลในโฟลเดอร์ {sync_dir} เรียบร้อยแล้ว")
        except Exception as e:
            print(f"[ERROR] มีข้อผิดพลาดในการล้างโฟลเดอร์ {sync_dir}: {e}")
    else:
        os.makedirs(sync_dir)
        print(f"[INFO] สร้างโฟลเดอร์ {sync_dir} ใหม่")

    print("\n[FINISH] รีเซตระบบสำเร็จ! พร้อมสำหรับการเริ่มพรีเซนต์ใหม่ครับ")
    print("-------------------------------------------------")

if __name__ == "__main__":
    confirm = input("คุณแน่ใจหรือไม่ว่าต้องการล้างข้อมูลทั้งหมด? (y/n): ")
    if confirm.lower() == 'y':
        reset_system()
    else:
        print("ยกเลิกการรีเซต")
