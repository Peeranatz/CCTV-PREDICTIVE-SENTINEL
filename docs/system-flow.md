# CCTV Predictive Sentinel - System Flow (1-Page Guide)

เอกสารนี้สรุปว่า "ระบบทำงานยังไง", "Dashboard ดึงข้อมูลจากไหน", และ "ส่วนไหนเป็น Real/Mock" แบบสั้นและตรงประเด็น

## 1) โครงสร้างการทำงานโดยรวม

```mermaid
flowchart TD
    A[Camera/File Source] --> B[main.py Pipeline]
    B --> C[Tracker: YOLO + ByteTrack]
    C --> D[Speed Estimator]
    D --> E[Trajectory Predictor]
    E --> F[Risk Engine]
    F --> G[Rule Engine]
    G --> H[(SQLite Event DB)]

    B --> I[OpenCV Visualizer Window]
    H --> J[Streamlit Dashboard]

    K[Mock Fallback] --> C
    L[Mock Alerts/Frame] --> J
```

## 2) Runtime Flow (ทีละเฟรม)

1. `main.py` โหลดค่า config จาก `config/settings.yaml`
2. เปิด source ภาพ (webcam/video)
3. ส่ง frame เข้า tracker
4. tracker คืนรายการ object ที่ติดตามอยู่ (tracks)
5. speed estimator คำนวณความเร็วจากประวัติการเคลื่อนที่
6. trajectory predictor ทำนายตำแหน่งอนาคต
7. risk engine ประเมินเหตุการณ์เสี่ยง
   - SPEEDING
   - COLLISION
   - ZONE_INTRUSION
8. rule engine ใช้ cooldown เพื่อกันแจ้งเตือนถี่เกินไป
9. alert ที่ผ่านเงื่อนไขจะถูกบันทึกลง SQLite
10. visualizer วาดผลบนเฟรม แล้วแสดงผ่าน OpenCV window

## 3) Dashboard ดึงอะไรจากไหน

### โหมดข้อมูลจริง (LIVE DB)

Dashboard จะพยายามอ่านข้อมูลล่าสุดจาก SQLite ผ่าน `EventDatabase.get_recent()`
- ถ้าอ่านได้และมีแถวข้อมูล -> แสดง KPI/Alert Feed/Charts จากข้อมูลจริง

### โหมดเดโม (DEMO MODE)

ถ้า DB ว่าง หรืออ่านไม่ได้ -> fallback ไปใช้ mock data ในไฟล์ dashboard
- mock alerts
- mock frame
- mock heatmap

หมายเหตุ: กล่องภาพใน dashboard ตอนนี้ยังเป็นภาพ mock visualization ไม่ใช่ภาพ stream สดจาก `main.py`

## 4) Real vs Mock (สถานะปัจจุบัน)

### Real
- เปิดกล้องหรือวิดีโอไฟล์ได้
- Pipeline รันจริงครบลำดับ
- บันทึก alert ลง SQLite ได้
- Dashboard อ่าน alert จาก DB ได้

### Mock/Fallback
- Tracker fallback ไป mock objects ได้ ถ้า YOLO/ByteTrack มีปัญหา
- Dashboard camera panel ยังใช้ mock frame
- Dashboard fallback เป็น mock alerts เมื่อ DB ไม่มีข้อมูล

## 5) จุดเชื่อมระหว่าง Backend กับ Dashboard

ปัจจุบันเชื่อมผ่านฐานข้อมูล (SQLite) ไม่ได้ต่อแบบ socket/stream โดยตรง

- `main.py` = Producer (เขียน events ลง DB)
- `dashboard/app.py` = Consumer (อ่าน events จาก DB)

## 6) เส้นทางไฟล์สำคัญที่ควรรู้

- Pipeline entrypoint: `main.py`
- Config loader: `src/utils/config.py`
- Camera source: `src/utils/camera.py`
- Tracker: `src/detection/tracker.py`
- Speed: `src/prediction/speed_estimator.py`
- Trajectory: `src/prediction/trajectory.py`
- Risk: `src/prediction/risk_engine.py`
- Rule/alert dispatch: `src/alert/rule_engine.py`
- DB layer: `src/utils/database.py`
- Dashboard: `src/dashboard/app.py`

## 7) Debug แบบเร็ว (เวลาไม่แน่ใจว่าตันตรงไหน)

1. เช็ก source เปิดได้หรือไม่ (camera/video)
2. ดู log ว่ามี tracks เกิดไหม
3. ดูว่ามี alerts ผ่าน cooldown ไหม
4. เช็ก DB มี records หรือยัง
5. ถ้า dashboard ไม่ขึ้นข้อมูลจริง ให้ดูว่า fallback ไป DEMO MODE หรือไม่

## 8) คำสั่งที่แนะนำ (ใช้ venv ของโปรเจกต์เท่านั้น)

- รัน pipeline วิดีโอเดโม:
  `powershell -ExecutionPolicy Bypass -File .\scripts\run_video.ps1`

- เปิด dashboard:
  `powershell -ExecutionPolicy Bypass -File .\scripts\run_dashboard.ps1`

- รัน tests:
  `powershell -ExecutionPolicy Bypass -File .\scripts\run_tests.ps1`
