# CCTV Predictive Sentinel

ระบบต้นแบบ AI + IoT สำหรับเฝ้าระวังความปลอดภัยในโรงงานแบบเชิงคาดการณ์ (Predictive Safety) โดยใช้ภาพจาก CCTV เดิมให้เกิดประโยชน์มากกว่าแค่ดูย้อนหลัง

เอกสารนี้เขียนเพื่อให้เพื่อนร่วมทีมสามารถ:

- โคลนโปรเจกต์แล้วรันได้ทันที
- เข้าใจว่าแต่ละโหมดคือ Real หรือ Mock
- รู้จุดเชื่อมระหว่าง Pipeline และ Dashboard
- Debug ปัญหาหน้างานได้เร็ว
- ทำงานร่วมกันใน Git ได้เป็นมาตรฐานเดียวกัน

## 1) ภาพรวมระบบ

ความสามารถหลักของโปรเจกต์:

- ตรวจจับและติดตามวัตถุจากกล้อง/วิดีโอ
- คำนวณความเร็วการเคลื่อนที่
- พยากรณ์ trajectory ล่วงหน้า
- ประเมินความเสี่ยงแบบ SPEEDING, COLLISION, ZONE_INTRUSION
- บันทึกเหตุการณ์ลง SQLite
- แสดงผลผ่าน Streamlit Dashboard พร้อม Video Test Lab

ไฟล์สำคัญ:

- Entry pipeline: `main.py`
- Dashboard: `src/dashboard/app.py`
- Config: `config/settings.yaml`
- Database layer: `src/utils/database.py`
- สคริปต์รันแบบบังคับใช้ venv โปรเจกต์: `scripts/*.ps1`

## 2) การติดตั้งแบบแนะนำ (Windows)

```powershell
git clone https://github.com/Peeranatz/-CCTV-PREDICTIVE-SENTINEL.git
Set-Location -Path .\-CCTV-PREDICTIVE-SENTINEL

# ติดตั้งครั้งแรก: สร้าง venv + ลง dependencies
scripts\setup.bat
```

หลังติดตั้งแล้ว ให้รันผ่านสคริปต์ใน `scripts` เป็นหลัก เพื่อป้องกันปัญหาใช้ Python ผิด environment

## 3) การติดตั้งแบบแนะนำ (Mac/Linux)

```bash
git clone https://github.com/Peeranatz/-CCTV-PREDICTIVE-SENTINEL.git
cd -CCTV-PREDICTIVE-SENTINEL

chmod +x scripts/setup.sh
./scripts/setup.sh

source venv/bin/activate
```

## 4) คำสั่งใช้งานหลัก

### 4.1 รัน Dashboard

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_dashboard.ps1
```

เปิดเบราว์เซอร์ที่ `http://localhost:8501`

### 4.2 รัน Pipeline โหมดเดโม

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_demo.ps1
```

เหมาะสำหรับเช็ก flow ทั้งระบบโดยไม่ต้องพึ่งโมเดลจริง

### 4.3 รัน Pipeline กับวิดีโอ

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_video.ps1
```

หรือระบุไฟล์เอง:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_video.ps1 -Source "data/sample_demo.mp4"
```

### 4.4 รัน Unit Tests

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_tests.ps1
```

## 5) การใช้งาน Dashboard แบบละเอียด

Dashboard มีโหมดสำคัญคือ `Video Test Lab` สำหรับอัปโหลดวิดีโอและวิเคราะห์แบบกึ่งเรียลไทม์

ขั้นตอนแนะนำ:

1. อัปโหลดวิดีโอในส่วน Video Test Lab
2. เปิด Zone Editor และเลือกระดับความเสี่ยงที่ต้องการวาด
3. วาดพื้นที่เสี่ยงบนเฟรมอ้างอิง
4. กดบันทึกโซนลง `config/settings.yaml` หากต้องการใช้งานต่อในการรันครั้งถัดไป
5. ตั้งค่า analysis options ตามสเปกเครื่องและจุดประสงค์
6. กดเริ่มวิเคราะห์
7. ตรวจผลลัพธ์จาก KPI, Event Log, Timeline, Preview Frame และไฟล์วิดีโอที่ annotate

คำอธิบาย options ที่ใช้บ่อย:

- `Use demo tracking`: เปิดเพื่อบังคับใช้เส้นทาง mock
- `Auto realtime on upload`: อัปโหลดแล้วเริ่มวิเคราะห์ทันที
- `Strict real mode`: ถ้าเจอ fallback จะถือว่าการรัน real ไม่ผ่าน
- `Export annotated video`: ส่งออกวิดีโอพร้อมกรอบ/ข้อความประกอบ
- `Max frames`: จำกัดจำนวนเฟรมเพื่อควบคุมเวลา
- `Frame stride`: ข้ามเฟรมเพื่อลดภาระเครื่อง

## 6) ความหมายสถานะ REAL/MOCK

ระบบรายงาน Analysis Mode เพื่อช่วยยืนยันความน่าเชื่อถือของการทดสอบ:

- `REAL_YOLO_BYTETRACK`: ใช้โมเดลและ tracker จริงครบเส้นทาง
- `MIXED_REAL_WITH_FALLBACK`: เริ่มแบบ real แต่บางช่วง fallback
- `MOCK_NO_MODEL`: ไม่พบ/ใช้โมเดลจริงไม่ได้ จึงใช้ mock
- `MOCK_DEMO`: ผู้ใช้เปิด demo mode ด้วยตนเอง

แนวทางตีความผล:

- งานที่ต้องการหลักฐานประสิทธิภาพโมเดล ควรใช้ `REAL_YOLO_BYTETRACK`
- ถ้าเป็น `MIXED` ให้ตรวจสาเหตุ fallback เพิ่มก่อนสรุปผล

## 7) โครงสร้างโปรเจกต์

```text
cctv-predictive-sentinel/
|- main.py
|- requirements.txt
|- .env.example
|- .gitignore
|- config/
|  `- settings.yaml
|- src/
|  |- detection/
|  |  |- detector.py
|  |  `- tracker.py
|  |- prediction/
|  |  |- speed_estimator.py
|  |  |- trajectory.py
|  |  `- risk_engine.py
|  |- alert/
|  |  `- rule_engine.py
|  |- dashboard/
|  |  `- app.py
|  `- utils/
|     |- camera.py
|     |- config.py
|     |- database.py
|     |- logger.py
|     `- visualizer.py
|- scripts/
|  |- setup.sh
|  |- setup.bat
|  |- run_demo.ps1
|  |- run_video.ps1
|  |- run_dashboard.ps1
|  |- run_tests.ps1
|  `- run_all.ps1
|- tests/
|- docs/
|  `- system-flow.md
|- data/
|- logs/
`- screenshots/
```

## 8) การตั้งค่าใน config/settings.yaml

ค่าที่ควรรู้ก่อนใช้งานจริง:

- `camera.source`
  - `0` คือ webcam ตัวแรก
  - ใส่ path วิดีโอ หรือ RTSP URL ได้
- `model.weights`
  - เช่น `yolov8n.pt`, `yolov8s.pt`
- `model.device`
  - `cpu` หรือ `cuda:0`
- `speed.pixels_per_meter`
  - ต้อง calibrate ตามมุมกล้องจริง
- `speed.speed_limit_kmh`
  - เกณฑ์ความเร็วสูงสุดที่ยอมรับ
- `prediction.lookahead_seconds`
  - ช่วงเวลาที่ใช้พยากรณ์ล่วงหน้า
- `prediction.collision_threshold_px`
  - ระยะที่ตีความเป็นเสี่ยงชน
- `zones`
  - พื้นที่เสี่ยงหลายระดับจาก Zone Editor

## 9) ระบบฐานข้อมูลและการเชื่อม Dashboard

สถาปัตยกรรมปัจจุบันเชื่อมผ่าน SQLite:

- `main.py` เป็นฝั่ง Producer เขียนเหตุการณ์ลง DB
- `src/dashboard/app.py` เป็นฝั่ง Consumer อ่านเหตุการณ์ขึ้นมาแสดง

ถ้าไม่มีข้อมูลใน DB หรืออ่านไม่ได้ Dashboard จะ fallback เป็น mock data ตามดีไซน์

## 10) มาตรฐานไฟล์ที่ควร Push และไม่ควร Push

ไฟล์ที่ควรอยู่ใน Git:

- โค้ดทั้งหมดใน `src`
- `config/settings.yaml`
- `scripts`
- `tests`
- เอกสารใน `docs`
- ไฟล์โครงสร้างว่างแบบ `.gitkeep`

ไฟล์ที่ไม่ควรถูก push:

- `venv/`, `.venv/`
- log runtime (`logs/*.log`)
- ไฟล์อัปโหลด (`data/uploads/`)
- ไฟล์ผลลัพธ์ (`data/outputs/`)
- ไฟล์ภาพชั่วคราวใน screenshots
- model weights ในเครื่อง (`*.pt`)
- วิดีโอสุ่มใน `data/*.mp4` ยกเว้น `data/sample_demo.mp4`

ตรวจเพิ่มได้จาก `.gitignore`

## 11) Troubleshooting ที่เจอบ่อย

### 11.1 เจอ `ModuleNotFoundError: cv2`

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

ยืนยันว่าใช้ interpreter จาก venv โปรเจกต์:

```powershell
.\venv\Scripts\python.exe -c "import sys; print(sys.executable)"
```

### 11.2 รันสคริปต์ PowerShell ไม่ได้เพราะ policy

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 11.3 Dashboard ขึ้น mock ทั้งที่อยากได้ real

- ปิด `Use demo tracking`
- ปิด `Strict real mode` ชั่วคราวเพื่อเช็กสาเหตุ
- ตรวจว่าโหลดโมเดลได้จริงและมีการตรวจจับเกิดขึ้น

### 11.4 ผลวิเคราะห์ช้าบนเครื่องสเปกต่ำ

- ลด `Max frames`
- เพิ่ม `Frame stride`
- ใช้ขนาดโมเดลเล็กลง เช่น `yolov8n.pt`

## 12) แนวทางทำงานร่วมกันในทีม

workflow แนะนำ:

1. `git pull` ก่อนเริ่มงานทุกครั้ง
2. แก้โค้ดและทดสอบในเครื่อง
3. รัน `scripts/run_tests.ps1`
4. อัปเดตเอกสารเมื่อเปลี่ยนพฤติกรรมระบบ
5. commit message ให้สื่อสารชัด เช่น
   - `feat: add timeline jump-to-event`
   - `fix: handle mock fallback counter safely`
   - `docs: rewrite README in Thai`

## 13) คำสั่ง Git พื้นฐานสำหรับโปรเจกต์นี้

```powershell
git status
git add .
git commit -m "docs: ปรับ README ภาษาไทยแบบละเอียด"
git push origin main
```

## 14) ขอบเขตงานปัจจุบัน

สถานะปัจจุบันของโปรเจกต์:

- มี pipeline ทำงานจริงได้
- มี dashboard สำหรับ test/inspect ได้ครบพอสำหรับ demo
- รองรับ fallback สำหรับสภาพแวดล้อมที่ยังไม่พร้อม model จริง
- มี unit tests สำหรับแกนหลัก

สำหรับ production จริงควรต่อยอดเรื่อง:

- model serving และ monitoring ที่เข้มขึ้น
- event streaming แบบ real-time (socket/message bus)
- ระบบ auth, audit trail และ retention policy

## 15) License

โปรเจกต์นี้เป็น prototype เพื่อการเรียนรู้/แข่งขัน หากต้องการใช้งานเชิงพาณิชย์ให้เพิ่มไฟล์ LICENSE และ policy ภายในองค์กรให้ชัดเจน
