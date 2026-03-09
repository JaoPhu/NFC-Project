# Tollway NFC System (Group Assignments 1-3)

ระบบจำลองการจัดการบัตรทางด่วนและร้านค้า (7-Eleven) ด้วย NFC Reader (ACR122U) 
พัฒนาด้วย Python โดยใช้แนวคิด Multi-threading และการซิงค์ข้อมูลผ่าน FTP

---

## 🛠 การติดตั้ง (Installation)

1. **ติดตั้ง Library ที่จำเป็น:**
   ```bash
   pip install pyscard pyftpdlib
   ```
   *หมายเหตุ: หากใช้ Windows และพบปัญหาในการติดตั้ง `pyscard` อาจต้องติดตั้ง [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) ก่อน*

2. **ตั้งค่ารหัสผ่านอีเมล (.env):**
   สร้างไฟล์ชื่อ `.env` ในโฟลเดอร์โปรเจกต์ (ถ้ายังไม่มี) และใส่ข้อมูลดังนี้:
   ```text
   EMAIL_SENDER=your_email@gmail.com
   EMAIL_PASSWORD=your_app_password
   ```
   *(ใช้ Gmail App Password 16 หลักเพื่อความปลอดภัย)*

---

## 🚀 วิธีการใช้งาน (How to Use)

### 1. ล้างข้อมูลเพื่อเริ่มใหม่ (Reset System)
ก่อนเริ่มพรีเซนต์งานทุกครั้ง แนะนำให้รันไฟล์นี้เพื่อล้างฐานข้อมูลเดิมและไฟล์บน FTP ทั้งหมด:
```bash
python reset_system.py
```
*พิมพ์ `y` เพื่อยืนยัน ข้อมูลจะถูกล้างและเริ่มจากศูนย์*

### 2. รันเซิร์ฟเวอร์ FTP จำลอง (Mock FTP Server)
หากไม่มีเซิร์ฟเวอร์จริง ให้เปิด Terminal ใหม่แล้วรันไฟล์นี้ค้างไว้:
```bash
python mock_ftp_server.py
```

### 3. รันระบบแต่ละส่วน (Application Modules)
เปิด Terminal แยกกันสำหรับแต่ละส่วนตามลำดับการพรีเซนต์:

* **ลงทะเบียนบัตร/เติมเงิน (7-Eleven):**
  ```bash
  python assignment3_7eleven.py
  ```
* **ด่านขาเข้า (Entry Gate):**
  ```bash
  python assignment1_entry.py
  ```
* **ด่านขาออก (Exit Gate):**
  ```bash
  python assignment2_exit.py
  ```

---

## 📋 ลำดับการพรีเซนต์ที่แนะนำ (Recommended Demo Flow)

1. ทำการ **Reset System** เพื่อโชว์ว่าระบบเริ่มจากศูนย์
2. รัน **7-Eleven** -> แตะบัตรใหม่ -> กรอกอีเมล -> รับ OTP ในเมล -> กรอกยืนยัน -> เติมเงิน (เช่น 500 บาท)
3. รัน **Entry Gate** -> แตะบัตร -> โชว์ยอดคงเหลือและสัญญาณเปิดไม้กั้น
4. รัน **Exit Gate** -> แตะบัตร -> โชว์การคำนวณเงิน, ยอดคงเหลือที่เหลืออยู่ และประวัติที่ซิงค์เข้า `travel_logs.json` อย่างถูกต้อง

---

## ⚙️ โครงสร้างโปรเจกต์
- `db_manager.py`: จัดการ SQLite ฐานข้อมูลในเครื่อง
- `ftp_manager.py`: จัดการการดาวน์โหลด/อัปโหลด และ Merge ข้อมูล JSON ผ่าน FTP
- `email_manager.py`: จัดการการส่ง OTP ผ่าน Gmail SMTP
- `NFC_Reader.py`: คลาสหลักสำหรับควบคุมเครื่องอ่าน ACR122U
- `config.py`: ศูนย์รวมการตั้งค่าระบบทั้งหมด
