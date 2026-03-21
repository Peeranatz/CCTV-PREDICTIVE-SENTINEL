# CCTV Predictive Sentinel

AI & IoT for real-time factory safety (DENSO Smart Safe Hackathon 2026).

This repository provides a working prototype for:

- Object detection + tracking from CCTV/video
- Speed estimation and trajectory prediction
- Risk evaluation (collision, zone intrusion, speeding)
- Alert handling and event logging
- Streamlit dashboard for analysis, video test lab, and diagnostics

## What Is Included

- Real pipeline entrypoint: `main.py`
- Streamlit dashboard with upload-and-analyze workflow: `src/dashboard/app.py`
- SQLite event storage: `src/utils/database.py`
- Config-driven zones and thresholds: `config/settings.yaml`
- PowerShell helper scripts that force project venv usage: `scripts/*.ps1`

## 1) Clone And Run (Recommended)

### Windows

```powershell
git clone https://github.com/Peeranatz/-CCTV-PREDICTIVE-SENTINEL.git
Set-Location -Path .\-CCTV-PREDICTIVE-SENTINEL

# one-time setup
scripts\setup.bat

# run dashboard
powershell -ExecutionPolicy Bypass -File .\scripts\run_dashboard.ps1
```

Open: `http://localhost:8501`

### Mac/Linux

```bash
git clone https://github.com/Peeranatz/-CCTV-PREDICTIVE-SENTINEL.git
cd -CCTV-PREDICTIVE-SENTINEL

# one-time setup
chmod +x scripts/setup.sh
./scripts/setup.sh

# run dashboard
source venv/bin/activate
python -m streamlit run src/dashboard/app.py
```

## 2) Core Run Commands

### Pipeline (OpenCV window)

```powershell
# demo mode (mock tracking path, no model requirement)
powershell -ExecutionPolicy Bypass -File .\scripts\run_demo.ps1

# video mode
powershell -ExecutionPolicy Bypass -File .\scripts\run_video.ps1

# custom video
powershell -ExecutionPolicy Bypass -File .\scripts\run_video.ps1 -Source "data/sample_demo.mp4"
```

### Tests

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_tests.ps1
```

## 3) Dashboard Workflow (Video Test Lab)

1. Upload a video in `Video Test Lab`.
2. Draw zones in `Zone Editor`.
	- Select `Editing risk level`: `HIGH`, `MEDIUM`, `LOW`
	- Draw rectangles directly on the video reference frame.
3. Optional: click `Save drawn zones to config/settings.yaml` to persist zones.
4. Configure analysis options:
	- `Use demo tracking`: OFF for real YOLO/ByteTrack attempt
	- `Auto realtime on upload`: ON to start immediately after upload
	- `Strict real mode`: ON to fail if fallback/mock path is used
	- `Export annotated video`: ON to download processed output
	- `Max frames`: suggested `300` for quick QA
	- `Frame stride`: suggested `1` (or `2` on slower machines)
5. Inspect outputs:
	- Analysis mode (`REAL_YOLO_BYTETRACK`, `MIXED...`, `MOCK...`)
	- FPS / latency metrics
	- Preview frames
	- Detected event log
	- Timeline scrubber and jump-to-event frame
	- Download annotated MP4

## 4) Analysis Mode Meaning

- `REAL_YOLO_BYTETRACK`: full real model + tracker path
- `MIXED_REAL_WITH_FALLBACK`: model started but fallback occurred some frames
- `MOCK_NO_MODEL`: model unavailable, running fallback path
- `MOCK_DEMO`: demo mode explicitly enabled

## 5) Configuration Reference

Main runtime config is in `config/settings.yaml`.

Important fields:

- `camera.source`: `0` webcam index, file path, or RTSP URL
- `model.weights`: YOLO weight file (e.g. `yolov8n.pt`)
- `model.device`: `cpu` or `cuda:0`
- `speed.pixels_per_meter`: camera calibration value
- `speed.speed_limit_kmh`: speed alert threshold
- `prediction.lookahead_seconds`: forecast horizon
- `prediction.collision_threshold_px`: collision distance threshold
- `zones`: polygon risk regions

## 6) Project Structure

```text
cctv-predictive-sentinel/
|- main.py
|- requirements.txt
|- config/
|  `- settings.yaml
|- src/
|  |- detection/
|  |- prediction/
|  |- alert/
|  |- dashboard/
|  `- utils/
|- scripts/
|  |- setup.bat
|  |- setup.sh
|  |- run_demo.ps1
|  |- run_video.ps1
|  |- run_dashboard.ps1
|  |- run_tests.ps1
|  `- run_all.ps1
|- tests/
|- data/
|- logs/
`- screenshots/
```

## 7) What Gets Committed vs Ignored

Included in git:

- Source code
- Config templates
- Tests
- Scripts
- `.gitkeep` placeholders

Ignored from git (important):

- `venv/`, `.venv/`
- runtime logs in `logs/*.log`
- uploaded videos in `data/uploads/`
- exported outputs in `data/outputs/`
- local screenshots and model weights (`*.pt`)

See `.gitignore` for full list.

## 8) Troubleshooting

### `ModuleNotFoundError: cv2`

Install deps into project venv and run with project Python:

```powershell
Set-Location .
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe main.py --source data/sample_demo.mp4
```

### PowerShell execution policy blocks scripts

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Dashboard canvas plugin compatibility issues

- Restart Streamlit after updates
- Ensure dependencies are installed from `requirements.txt`

## 9) Development Notes

- Tests currently validate core pipeline modules (`11 passed` expected).
- Dashboard has both real-data and fallback/mock behavior by design.
- For production real-time deployment, consider continuous camera service + websocket/event bus architecture.

## 10) License / Usage

Prototype for educational/hackathon use. Add your preferred license in a `LICENSE` file if required.
