"""
Streamlit Dashboard — CCTV Predictive Sentinel
Run: streamlit run src/dashboard/app.py
"""

import sys, random, time
from pathlib import Path
from datetime import datetime, timedelta
import streamlit as st
import numpy as np
import cv2
import pandas as pd
import plotly.express as px
import yaml
from PIL import Image

# Compatibility patch for streamlit-drawable-canvas on newer Streamlit versions.
try:
    import streamlit.elements.image as _st_image
    from streamlit.elements.lib import image_utils as _image_utils
    from streamlit.elements.lib.layout_utils import LayoutConfig as _LayoutConfig

    def _legacy_image_to_url(image, width, clamp, channels, output_format, image_id):
        layout = _LayoutConfig(width=width)
        return _image_utils.image_to_url(
            image, layout, clamp, channels, output_format, image_id
        )

    _st_image.image_to_url = _legacy_image_to_url
except Exception:
    pass

try:
    from streamlit_drawable_canvas import st_canvas

    _CANVAS_OK = True
except Exception:
    _CANVAS_OK = False

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

st.set_page_config(page_title="Sentinel Dashboard", page_icon="🛡️", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@600;700&family=Share+Tech+Mono&display=swap');
html,body,[class*="css"]{font-family:'Rajdhani',sans-serif;}
.stApp{background:#080d18;color:#dce6f0;}
.hdr{background:linear-gradient(135deg,#0d1b2a,#1a0505);border:1px solid #c1121f;
     border-radius:8px;padding:16px 24px;margin-bottom:16px;}
.htitle{font-size:1.9rem;font-weight:700;color:#e63946;letter-spacing:2px;margin:0;}
.hsub{font-size:.85rem;color:#6b7a8d;margin:0;font-family:'Share Tech Mono',monospace;}
.kpi{background:#0f1923;border:1px solid #1c2b3a;border-radius:8px;padding:16px;text-align:center;}
.kpi.r{border-color:#e63946;} .kpi.o{border-color:#f4a261;} .kpi.t{border-color:#2a9d8f;}
.kval{font-size:2.4rem;font-weight:700;font-family:'Share Tech Mono',monospace;line-height:1;}
.klbl{font-size:.72rem;color:#6b7a8d;text-transform:uppercase;letter-spacing:1.5px;margin-top:4px;}
.aitem{background:#0f1923;border-left:4px solid;border-radius:3px;
       padding:8px 12px;margin-bottom:6px;font-family:'Share Tech Mono',monospace;font-size:.78rem;}
.aC{border-color:#e63946;background:#160508;} .aH{border-color:#f4a261;background:#160d05;}
.aM{border-color:#e9c46a;background:#15130a;}
.sec{font-size:.7rem;text-transform:uppercase;letter-spacing:2px;color:#6b7a8d;
     border-bottom:1px solid #1c2b3a;padding-bottom:5px;margin-bottom:10px;}
.live{display:inline-block;padding:3px 10px;border-radius:20px;background:#e63946;
      color:white;font-size:.7rem;font-weight:700;animation:pulse 1.5s infinite;}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.4}}
#MainMenu,footer,header{visibility:hidden;}
.zone-legend{display:flex;gap:14px;align-items:center;flex-wrap:wrap;
             background:#0f1923;border:1px solid #1c2b3a;border-radius:6px;
             padding:9px 14px;margin-bottom:8px;}
.zone-dot{width:13px;height:13px;border-radius:3px;display:inline-block;flex-shrink:0;}
.zone-label{font-size:.77rem;color:#a0b0c0;font-family:'Share Tech Mono',monospace;}
.zone-hint{margin-left:auto;font-size:.68rem;color:#6b7a8d;font-family:'Share Tech Mono',monospace;}
</style>""",
    unsafe_allow_html=True,
)

# ── Risk level → visual style map ─────────────────────────────────
_RISK_STYLES = {
    "HIGH": {
        "stroke": "#ff3b30",
        "fill": "rgba(255,59,48,0.14)",
        "cv2_bgr": [0, 0, 255],
    },
    "MEDIUM": {
        "stroke": "#ff9f0a",
        "fill": "rgba(255,159,10,0.14)",
        "cv2_bgr": [0, 100, 255],
    },
    "LOW": {
        "stroke": "#ffd60a",
        "fill": "rgba(255,214,10,0.14)",
        "cv2_bgr": [0, 255, 255],
    },
}
# Map stroke hex → risk level for parsing canvas output
_STROKE_TO_RISK = {v["stroke"]: k for k, v in _RISK_STYLES.items()}


# ── Mock data ─────────────────────────────────────────────────────
def mock_alerts(n=55):
    T = ["COLLISION", "SPEEDING", "ZONE_INTRUSION"]
    L = {"COLLISION": "CRITICAL", "SPEEDING": "HIGH", "ZONE_INTRUSION": "MEDIUM"}
    now = datetime.now()
    rows = []
    for i in range(n):
        t = random.choice(T)
        rows.append(
            dict(
                time=now - timedelta(seconds=random.randint(0, 3600)),
                type=t,
                level=L[t],
                object=random.choice(["person", "forklift", "car"]),
                track_id=random.randint(1, 12),
                speed_kmh=round(random.uniform(11, 28), 1) if t == "SPEEDING" else 0,
                zone=random.choice(["โซนเครื่องจักร A", "ทางแยกหลัก", "—"]),
            )
        )
    return (
        pd.DataFrame(rows).sort_values("time", ascending=False).reset_index(drop=True)
    )


def mock_frame(w=640, h=360, n=0):
    c = np.zeros((h, w, 3), np.uint8)
    c[:] = (12, 17, 28)
    for x in range(0, w, 80):
        cv2.line(c, (x, 0), (x, h), (20, 30, 45), 1)
    for y in range(0, h, 60):
        cv2.line(c, (0, y), (w, y), (20, 30, 45), 1)
    cv2.rectangle(c, (60, 140), (280, 310), (0, 0, 100), -1)
    cv2.rectangle(c, (60, 140), (280, 310), (0, 0, 200), 2)
    cv2.putText(
        c, "DANGER ZONE", (70, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (80, 80, 200), 1
    )
    px_x = (80 + n * 4) % w
    cv2.rectangle(c, (px_x - 15, 110), (px_x + 15, 200), (233, 180, 86), 2)
    cv2.putText(
        c,
        "person#1 | 5.3km/h",
        (px_x - 40, 100),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.32,
        (233, 180, 86),
        1,
    )
    fx = max(60, w - 160 - n * 5)
    cv2.rectangle(c, (fx - 50, 195), (fx + 50, 285), (0, 94, 213), 2)
    cv2.putText(
        c,
        "forklift#2 | 13km/h",
        (fx - 55, 188),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.32,
        (0, 165, 255),
        1,
    )
    for i in range(0, 50, 8):
        cv2.circle(c, (px_x + i, 155), 2, (60, 200, 200), -1)
        cv2.circle(c, (fx - i, 240), 2, (60, 200, 200), -1)
    if abs(px_x - fx) < 130:
        cv2.rectangle(c, (0, 0), (w, 30), (0, 0, 160), -1)
        cv2.putText(
            c,
            "COLLISION RISK — forklift#2 vs person#1 in 2.1s",
            (6, 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (255, 255, 255),
            1,
        )
    return cv2.cvtColor(c, cv2.COLOR_BGR2RGB)


def mock_heatmap(w=640, h=240):
    hm = np.zeros((h, w), np.float32)
    for cx, cy, s in [(160, 140, 45), (400, 100, 40), (500, 190, 35), (300, 160, 50)]:
        for _ in range(300):
            x = int(cx + random.gauss(0, s))
            y = int(cy + random.gauss(0, s))
            if 0 <= x < w and 0 <= y < h:
                hm[y, x] += 1
    n = cv2.normalize(hm, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    return cv2.cvtColor(
        cv2.applyColorMap(cv2.GaussianBlur(n, (31, 31), 0), cv2.COLORMAP_JET),
        cv2.COLOR_BGR2RGB,
    )


def load_real():
    try:
        from src.utils.database import EventDatabase
        from src.utils.config import get_config

        cfg = get_config()
        db = EventDatabase(cfg.database.url)
        rows = db.get_recent(200)
        if rows:
            df = pd.DataFrame(rows)
            df["time"] = pd.to_datetime(df["timestamp"])
            df.rename(
                columns={"alert_type": "type", "risk_level": "level"}, inplace=True
            )
            return df
    except:
        pass
    return None


def _event_to_row(event, index, frame_no=None):
    return {
        "idx": index,
        "frame_no": frame_no,
        "type": event.alert_type,
        "level": event.risk_level,
        "track_ids": ",".join(map(str, event.track_ids)),
        "classes": ",".join(event.class_names),
        "speed_kmh": round(float(event.speed_kmh or 0.0), 2),
        "zone": event.zone_name or "-",
        "tte_sec": (
            None
            if event.time_to_event_sec is None
            else round(float(event.time_to_event_sec), 2)
        ),
        "description": event.description,
    }


def _read_first_frame_rgb(video_path: Path):
    cap = cv2.VideoCapture(str(video_path))
    ok, frame = cap.read()
    cap.release()
    if not ok or frame is None:
        return None
    return Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))


def _zones_from_unified_canvas(json_data: dict) -> list:
    """
    Parse zones from canvas. Supports rect and path (polygon) objects.

    fabric.js path coordinate system:
      - path commands are relative to the object's own center (pathOffset)
      - left/top is the object's top-left corner on canvas
      - actual canvas position = left + pathOffset.x + point.x * scaleX
    """
    import re

    if not json_data or "objects" not in json_data:
        return []
    zones = []
    counters = {r: 0 for r in _RISK_STYLES}

    for obj in json_data["objects"]:
        stroke = obj.get("stroke", "").lower().strip()
        risk = _STROKE_TO_RISK.get(stroke, "HIGH")
        obj_type = obj.get("type", "")
        poly = None

        if obj_type == "rect":
            left = float(obj.get("left", 0))
            top = float(obj.get("top", 0))
            width = float(obj.get("width", 0)) * float(obj.get("scaleX", 1))
            height = float(obj.get("height", 0)) * float(obj.get("scaleY", 1))
            if width <= 5 or height <= 5:
                continue
            poly = [
                [left, top],
                [left + width, top],
                [left + width, top + height],
                [left, top + height],
            ]

        elif obj_type == "path":
            path_data = obj.get("path", "")
            raw_pts = []

            if isinstance(path_data, list):
                # fabric.js list-of-commands format: [["M",x,y],["L",x,y],...,"Z"]
                for cmd in path_data:
                    if (
                        isinstance(cmd, (list, tuple))
                        and len(cmd) >= 3
                        and cmd[0] in ("M", "L")
                    ):
                        raw_pts.append([float(cmd[1]), float(cmd[2])])
            elif isinstance(path_data, str):
                for m in re.finditer(
                    r"[ML]\s*([\d.\-]+)[,\s]\s*([\d.\-]+)", path_data, re.I
                ):
                    raw_pts.append([float(m.group(1)), float(m.group(2))])

            if len(raw_pts) < 3:
                continue

            # fabric.js stores path points relative to the object's bounding-box center.
            # pathOffset is the shift from top-left to center.
            ox = float(obj.get("left", 0))
            oy = float(obj.get("top", 0))
            sx = float(obj.get("scaleX", 1))
            sy = float(obj.get("scaleY", 1))
            po = obj.get("pathOffset") or {}
            pox = float(po.get("x", 0)) if isinstance(po, dict) else 0.0
            poy = float(po.get("y", 0)) if isinstance(po, dict) else 0.0

            # canvas_x = ox + (pt_x - pox) * sx
            # canvas_y = oy + (pt_y - poy) * sy
            poly = [
                [int(ox + (p[0] - pox) * sx), int(oy + (p[1] - poy) * sy)]
                for p in raw_pts
            ]

        if poly is None or len(poly) < 3:
            continue

        counters[risk] += 1
        zones.append(
            {
                "name": f"USER_ZONE_{risk}_{counters[risk]}",
                "risk_level": risk,
                "color": _RISK_STYLES[risk]["cv2_bgr"],
                "polygon": [[int(p[0]), int(p[1])] for p in poly],
            }
        )
    return zones


def _save_zones_to_settings(zone_specs):
    cfg_path = ROOT / "config" / "settings.yaml"
    with cfg_path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    raw["zones"] = zone_specs
    with cfg_path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(raw, f, sort_keys=False, allow_unicode=True)


def _nearest_frame_key(frame_bank, target_frame_no):
    if not frame_bank:
        return None
    keys = sorted(frame_bank.keys())
    return min(keys, key=lambda k: abs(k - target_frame_no))


def analyze_uploaded_video(
    video_path,
    demo_mode,
    max_frames,
    frame_stride,
    save_to_db,
    custom_zones=None,
    live_placeholders=None,
    strict_real_mode=False,
    export_annotated_video=False,
):
    from src.utils.config import AppConfig
    from src.utils.visualizer import SceneVisualizer
    from src.utils.database import EventDatabase
    from src.detection.tracker import MultiObjectTracker
    from src.prediction.speed_estimator import SpeedEstimator
    from src.prediction.trajectory import TrajectoryPredictor
    from src.prediction.risk_engine import RiskEngine
    from src.alert.rule_engine import RuleEngine

    cfg = AppConfig.from_yaml(ROOT / "config" / "settings.yaml")
    yolo = None
    if not demo_mode:
        try:
            from ultralytics import YOLO

            yolo = YOLO(cfg.model.weights)
        except Exception:
            yolo = None

    zones_for_analysis = custom_zones if custom_zones else cfg.zones
    tracker = MultiObjectTracker(yolo, cfg.tracking.max_age, cfg.camera.fps)
    speed_est = SpeedEstimator(
        cfg.speed.pixels_per_meter,
        cfg.camera.fps,
        cfg.speed.smoothing_frames,
        cfg.speed.speed_limit_kmh,
        cfg.speed.min_speed_threshold,
    )
    traj_pred = TrajectoryPredictor(
        cfg.prediction.lookahead_seconds,
        cfg.camera.fps,
        cfg.prediction.kalman_process_noise,
        cfg.prediction.kalman_measurement_noise,
    )
    risk_eng = RiskEngine(
        cfg.prediction.collision_threshold_px, zones_for_analysis, cfg.camera.fps
    )
    rule_eng = RuleEngine(
        cfg.alerts.cooldown_seconds,
        "",
        False,
        cfg.alerts.mqtt_broker,
        cfg.alerts.mqtt_port,
        cfg.alerts.mqtt_topic_alert,
    )
    db = EventDatabase(cfg.database.url, cfg.database.echo)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open uploaded video: {video_path}")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    source_fps = float(cap.get(cv2.CAP_PROP_FPS) or cfg.camera.fps or 30.0)
    viz = None
    events, preview_frames, events_with_frame = [], [], []
    frame_bank = {}
    processed = frame_idx = 0
    limit = max_frames if max_frames > 0 else total_frames
    frame_process_ms = []
    wall_t0 = time.perf_counter()
    frame_bank_step = max(1, limit // 120)
    output_video_path = writer = None

    if export_annotated_video:
        out_dir = ROOT / "data" / "outputs"
        out_dir.mkdir(parents=True, exist_ok=True)
        _ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_video_path = out_dir / f"annotated_{_ts}_{video_path.stem}.mp4"

    while processed < limit:
        frame_t0 = time.perf_counter()
        ret, frame = cap.read()
        if not ret:
            break
        if frame_idx % frame_stride != 0:
            frame_idx += 1
            continue
        if viz is None:
            h, w = frame.shape[:2]
            viz = SceneVisualizer(w, h, zones_for_analysis)
            if output_video_path is not None:
                writer = cv2.VideoWriter(
                    str(output_video_path),
                    cv2.VideoWriter_fourcc(*"mp4v"),
                    source_fps,
                    (w, h),
                )

        tracks = tracker.update(
            frame,
            cfg.model.confidence,
            cfg.model.iou,
            cfg.model.classes,
            cfg.model.device,
            cfg.model.imgsz,
        )
        speed_est.update(tracks)
        paths = {
            t.track_id: traj_pred.update_and_predict(t.track_id, t.cx, t.cy)
            for t in tracks
        }
        raw, tracks = risk_eng.evaluate(tracks, paths)
        fired = rule_eng.process(raw)
        if save_to_db:
            for alert in fired:
                db.save_alert(alert)
        events.extend(fired)
        for alert in fired:
            events_with_frame.append((alert, processed + 1))
        out = viz.draw(frame, tracks, paths, raw)
        if writer is not None:
            writer.write(out)

        snap_step = max(1, limit // 6)
        if len(preview_frames) < 6 and processed % snap_step == 0:
            preview_frames.append(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
        if processed % frame_bank_step == 0 or len(fired) > 0:
            frame_bank[processed + 1] = cv2.cvtColor(out, cv2.COLOR_BGR2RGB)

        if live_placeholders is not None:
            rgb = cv2.cvtColor(out, cv2.COLOR_BGR2RGB)
            live_placeholders["frame"].image(rgb, use_container_width=True)
            live_placeholders["progress"].progress(
                min(1.0, (processed + 1) / max(1, limit))
            )
            live_placeholders["status"].caption(
                f"frame {processed+1}/{limit} · alerts: {len(events)}"
            )
            # Push live alert rows so dashboard can render them in realtime
            if "alerts" in live_placeholders and len(events_with_frame) > 0:
                live_rows = [
                    _event_to_row(e, i + 1, fn)
                    for i, (e, fn) in enumerate(events_with_frame)
                ]
                live_placeholders["alerts"]["data"] = live_rows
            time.sleep(min(0.05, 1.0 / source_fps))

        frame_process_ms.append((time.perf_counter() - frame_t0) * 1000.0)
        processed += 1
        frame_idx += 1

    cap.release()
    if writer is not None:
        writer.release()
    wall_elapsed = max(1e-6, time.perf_counter() - wall_t0)

    rows = [_event_to_row(e, i + 1, fn) for i, (e, fn) in enumerate(events_with_frame)]
    alert_df = pd.DataFrame(rows)
    fallback_count = int(getattr(tracker, "mock_fallback_count", 0))
    if demo_mode:
        analysis_mode = "MOCK_DEMO"
    elif yolo is None:
        analysis_mode = "MOCK_NO_MODEL"
    elif fallback_count > 0:
        analysis_mode = "MIXED_REAL_WITH_FALLBACK"
    else:
        analysis_mode = "REAL_YOLO_BYTETRACK"

    summary = {
        "processed_frames": processed,
        "total_frames": total_frames,
        "alerts_total": len(rows),
        "collisions": (
            int((alert_df["type"] == "COLLISION").sum()) if len(alert_df) else 0
        ),
        "speeding": int((alert_df["type"] == "SPEEDING").sum()) if len(alert_df) else 0,
        "zone_intrusions": (
            int((alert_df["type"] == "ZONE_INTRUSION").sum()) if len(alert_df) else 0
        ),
        "analysis_mode": analysis_mode,
        "yolo_loaded": bool(yolo is not None),
        "mock_fallback_count": fallback_count,
        "effective_fps": round(processed / wall_elapsed, 2),
        "avg_process_ms": round(
            float(np.mean(frame_process_ms)) if frame_process_ms else 0.0, 2
        ),
        "p95_process_ms": round(
            float(np.percentile(frame_process_ms, 95)) if frame_process_ms else 0.0, 2
        ),
        "strict_real_mode": bool(strict_real_mode),
        "strict_real_passed": bool(analysis_mode == "REAL_YOLO_BYTETRACK"),
    }
    return {
        "summary": summary,
        "alerts": alert_df,
        "previews": preview_frames,
        "video_path": str(video_path),
        "output_video_path": str(output_video_path) if output_video_path else None,
        "frame_bank": frame_bank,
        "frame_bank_step": frame_bank_step,
    }


# ── Session state init ────────────────────────────────────────────
if "fn" not in st.session_state:
    st.session_state.fn = 0
if "video_lab_result" not in st.session_state:
    st.session_state.video_lab_result = None
if "video_lab_last_token" not in st.session_state:
    st.session_state.video_lab_last_token = None
if "video_lab_zone_specs" not in st.session_state:
    st.session_state.video_lab_zone_specs = []
if "video_lab_canvas_data" not in st.session_state:
    st.session_state.video_lab_canvas_data = None
if "live_alert_rows" not in st.session_state:
    st.session_state.live_alert_rows = []

real = load_real()
df = real if real is not None else mock_alerts()
mode = "LIVE DB" if real is not None else "DEMO MODE"

# ── Header ────────────────────────────────────────────────────────
st.markdown(
    f"""<div class="hdr">
  <div><p class="htitle">🛡️ CCTV PREDICTIVE SENTINEL</p>
  <p class="hsub">AI & IoT for Real-Time Factory Safety · DENSO Smart Safe Hackathon 2026</p></div>
  <div style="margin-left:auto"><span class="live">● LIVE</span>
  <span style="color:#6b7a8d;font-size:.75rem;margin-left:8px">{mode}</span></div>
</div>""",
    unsafe_allow_html=True,
)

# ── Video Test Lab ────────────────────────────────────────────────
st.markdown(
    '<p class="sec">🎬 Video Test Lab (Upload & Analyze)</p>', unsafe_allow_html=True
)

v1, v2, v3 = st.columns([2, 1, 1])
with v1:
    uploaded_video = st.file_uploader(
        "Upload video for real pipeline test",
        type=["mp4", "avi", "mov", "mkv"],
        key="video_lab_uploader",
    )
with v2:
    lab_demo = st.toggle(
        "Use demo tracking",
        value=False,
        key="video_lab_demo_toggle",
        help="ON = mock tracker fallback only, OFF = try YOLO/ByteTrack first",
    )
    save_lab_to_db = st.checkbox(
        "Save alerts to DB", value=False, key="video_lab_save_db"
    )
    auto_realtime = st.checkbox(
        "Auto realtime on upload", value=True, key="video_lab_auto"
    )
    strict_real = st.checkbox("Strict real mode", value=False, key="video_lab_strict")
    export_video = st.checkbox(
        "Export annotated video", value=True, key="video_lab_export_video"
    )
with v3:
    max_frames = st.number_input(
        "Max frames", min_value=60, max_value=5000, value=300, step=30
    )
    frame_stride = st.number_input(
        "Frame stride", min_value=1, max_value=10, value=1, step=1
    )

if uploaded_video is not None:
    # Save upload
    upload_dir = ROOT / "data" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uploaded_video.name
    saved_video_path = upload_dir / safe_name
    with saved_video_path.open("wb") as out:
        out.write(uploaded_video.getbuffer())

    custom_zones = None

    if _CANVAS_OK:
        first_frame = _read_first_frame_rgb(saved_video_path)
        if first_frame is not None:
            _orig_w, _orig_h = first_frame.size
            # Cap canvas to 800px wide so it fits the column cleanly
            CANVAS_MAX_W = 800
            if _orig_w > CANVAS_MAX_W:
                _scale = CANVAS_MAX_W / _orig_w
                canvas_w = CANVAS_MAX_W
                canvas_h = int(_orig_h * _scale)
                first_frame = first_frame.resize((canvas_w, canvas_h))
            else:
                _scale = 1.0
                canvas_w, canvas_h = _orig_w, _orig_h
            # Store scale so we can map canvas coords → video coords for analysis
            _canvas_to_video_sx = _orig_w / canvas_w
            _canvas_to_video_sy = _orig_h / canvas_h

            # ── Two-column layout: canvas LEFT, controls RIGHT ─────
            col_canvas, col_panel = st.columns([3, 1])

            with col_panel:
                st.markdown(
                    '<p class="sec">🗺️ ROI Zone Editor</p>', unsafe_allow_html=True
                )

                st.markdown(
                    """
<div style="display:flex;flex-direction:column;gap:5px;margin-bottom:10px;">
  <div style="display:flex;align-items:center;gap:8px;">
    <span class="zone-dot" style="background:#ff3b30"></span>
    <span class="zone-label">HIGH risk</span>
  </div>
  <div style="display:flex;align-items:center;gap:8px;">
    <span class="zone-dot" style="background:#ff9f0a"></span>
    <span class="zone-label">MEDIUM risk</span>
  </div>
  <div style="display:flex;align-items:center;gap:8px;">
    <span class="zone-dot" style="background:#ffd60a"></span>
    <span class="zone-label">LOW risk</span>
  </div>
</div>""",
                    unsafe_allow_html=True,
                )

                edit_risk = st.radio(
                    "Draw as",
                    ["HIGH", "MEDIUM", "LOW"],
                    key="video_zone_edit_risk",
                )
                draw_mode_label = st.radio(
                    "Tool",
                    ["▭ Rectangle", "⬡ Polygon (free shape)", "↕ Move/Resize"],
                    key="video_zone_draw_mode",
                    help="Rectangle = drag box · Polygon = click points then double-click to close · Move/Resize = edit existing zones",
                )
                draw_mode = {
                    "▭ Rectangle": "rect",
                    "⬡ Polygon (free shape)": "polygon",
                    "↕ Move/Resize": "transform",
                }[draw_mode_label]
                if draw_mode == "polygon":
                    st.caption("Click to place points · double-click to close shape")

                st.markdown("---")

                # Live zone summary
                zone_specs = _zones_from_unified_canvas(
                    st.session_state.video_lab_canvas_data
                )
                st.session_state.video_lab_zone_specs = zone_specs

                # Always compute scaled zones (canvas → video pixel coords)
                from src.utils.config import ZoneConfig

                scaled_zone_specs = []
                for z in zone_specs:
                    scaled_poly = [
                        [
                            int(p[0] * _canvas_to_video_sx),
                            int(p[1] * _canvas_to_video_sy),
                        ]
                        for p in z["polygon"]
                    ]
                    scaled_zone_specs.append({**z, "polygon": scaled_poly})

                if zone_specs:
                    counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
                    for z in zone_specs:
                        counts[z["risk_level"]] += 1
                    for risk, cnt in counts.items():
                        if cnt:
                            clr = _RISK_STYLES[risk]["stroke"]
                            st.markdown(
                                f'<div style="font-size:.78rem;color:{clr};'
                                + f'font-family:Share Tech Mono,monospace;margin-bottom:3px;">'
                                + f"● {risk} &nbsp;×{cnt}</div>",
                                unsafe_allow_html=True,
                            )
                    custom_zones = [ZoneConfig(**z) for z in scaled_zone_specs]
                else:
                    st.caption("Draw zones on the frame · select risk level above")

                st.markdown("---")

                if zone_specs:
                    if st.button(
                        "💾 Save zones",
                        key="video_lab_save_zones",
                        use_container_width=True,
                    ):
                        _save_zones_to_settings(zone_specs)
                        st.success("Saved to settings.yaml")

                if st.button(
                    "🗑️ Clear all", key="video_zone_clear_all", use_container_width=True
                ):
                    st.session_state.video_lab_canvas_data = None
                    st.rerun()

                st.markdown("---")

                run_now = False
                token = (
                    uploaded_video.name
                    + ":"
                    + str(uploaded_video.size)
                    + ":"
                    + str(getattr(uploaded_video, "file_id", ""))
                )
                if auto_realtime and st.session_state.video_lab_last_token != token:
                    run_now = True
                if st.button(
                    "▶ Run analysis",
                    type="primary",
                    key="video_lab_run",
                    use_container_width=True,
                ):
                    run_now = True

            # ── placeholders always defined before run_now ────────
            live_canvas_img = None
            live_progress_bar = None
            live_status_txt = None

            with col_canvas:
                lab = st.session_state.get("video_lab_result")

                if lab is not None and lab.get("frame_bank"):
                    # After analysis: show latest annotated frame with ROI overlay
                    last_key = max(lab["frame_bank"].keys())
                    last_rgb = lab["frame_bank"][last_key]

                    # Draw zone polygons (video-scale coords) on top of result frame
                    _draw_zones = scaled_zone_specs if zone_specs else []
                    if _draw_zones:
                        overlay_img = np.array(last_rgb).copy()
                        overlay = overlay_img.copy()
                        for z in _draw_zones:
                            pts = np.array(z["polygon"], dtype=np.int32)
                            bgr = z["color"][::-1]
                            cv2.fillPoly(overlay, [pts], bgr)
                            cv2.polylines(overlay_img, [pts], True, bgr, 2)
                            cx = int(np.mean([p[0] for p in z["polygon"]]))
                            cy = int(np.mean([p[1] for p in z["polygon"]]))
                            cv2.putText(
                                overlay_img,
                                z["name"].replace("USER_ZONE_", ""),
                                (cx - 20, cy),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.5,
                                bgr,
                                1,
                            )
                        overlay_img = cv2.addWeighted(overlay, 0.2, overlay_img, 0.8, 0)
                        display_frame = Image.fromarray(overlay_img)
                    else:
                        display_frame = Image.fromarray(last_rgb)

                    st.image(
                        display_frame,
                        use_container_width=True,
                        caption=f"Analyzed frame {last_key} — Clear zones or re-run to update",
                    )

                    # placeholders below the image for potential re-run
                    live_canvas_img = st.empty()
                    live_progress_bar = st.empty()
                    live_status_txt = st.empty()

                else:
                    # Before analysis: show drawable canvas with first frame
                    style = _RISK_STYLES[edit_risk]
                    canvas_result = st_canvas(
                        fill_color=style["fill"],
                        stroke_width=2,
                        stroke_color=style["stroke"],
                        background_image=first_frame,
                        update_streamlit=True,
                        height=canvas_h,
                        width=canvas_w,
                        drawing_mode=draw_mode,
                        key="video_zone_canvas_unified",
                    )
                    if canvas_result.json_data is not None:
                        st.session_state.video_lab_canvas_data = canvas_result.json_data

                    # placeholders below canvas for live analysis feed
                    live_canvas_img = st.empty()
                    live_progress_bar = st.empty()
                    live_status_txt = st.empty()

            if run_now:
                # Reset so canvas (not result image) shows during analysis
                st.session_state.video_lab_result = None
                st.session_state.live_alert_rows = []
                st.session_state.video_lab_last_token = token
                _live_alerts_bus = {"data": []}
                _ph = {}
                if live_canvas_img is not None:
                    _ph["frame"] = live_canvas_img
                if live_progress_bar is not None:
                    _ph["progress"] = live_progress_bar
                if live_status_txt is not None:
                    _ph["status"] = live_status_txt
                _ph["alerts"] = _live_alerts_bus
                with st.spinner("Analyzing..."):
                    st.session_state.video_lab_result = analyze_uploaded_video(
                        saved_video_path,
                        bool(lab_demo),
                        int(max_frames),
                        int(frame_stride),
                        bool(save_lab_to_db),
                        custom_zones=custom_zones,
                        live_placeholders=_ph,
                        strict_real_mode=bool(strict_real),
                        export_annotated_video=bool(export_video),
                    )
                if st.session_state.video_lab_result is not None:
                    final_alerts = st.session_state.video_lab_result["alerts"]
                    if len(final_alerts):
                        final_alerts["time"] = datetime.now()
                        st.session_state.live_alert_rows = final_alerts.to_dict(
                            "records"
                        )
                st.rerun()
    else:
        st.warning("Install `streamlit-drawable-canvas` to enable the ROI editor.")

# ── Analysis results ──────────────────────────────────────────────
lab_result = st.session_state.video_lab_result
if lab_result is not None:
    st.success("Video analysis completed")
    s = lab_result["summary"]
    mode_map = {
        "REAL_YOLO_BYTETRACK": ("success", "Analysis mode: REAL_YOLO_BYTETRACK"),
        "MIXED_REAL_WITH_FALLBACK": (
            "warning",
            f"Analysis mode: MIXED_REAL_WITH_FALLBACK (fallback ×{s['mock_fallback_count']})",
        ),
        "MOCK_NO_MODEL": ("warning", "Analysis mode: MOCK_NO_MODEL"),
        "MOCK_DEMO": ("info", "Analysis mode: MOCK_DEMO"),
    }
    fn, msg = mode_map.get(s["analysis_mode"], ("info", s["analysis_mode"]))
    getattr(st, fn)(msg)

    if s.get("strict_real_mode"):
        (st.success if s.get("strict_real_passed") else st.error)(
            "Strict Real Mode: " + ("PASSED" if s["strict_real_passed"] else "FAILED")
        )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Frames Processed", s["processed_frames"])
    m2.metric("Total Alerts", s["alerts_total"])
    m3.metric("Collision Alerts", s["collisions"])
    m4.metric("Speeding Alerts", s["speeding"])
    p1, p2, p3 = st.columns(3)
    p1.metric("Effective FPS", s.get("effective_fps", 0.0))
    p2.metric("Avg Latency (ms/frame)", s.get("avg_process_ms", 0.0))
    p3.metric("P95 Latency (ms/frame)", s.get("p95_process_ms", 0.0))

    alerts_df = lab_result["alerts"]
    if len(alerts_df):
        st.markdown("Detected event log")
        st.dataframe(alerts_df, use_container_width=True, height=260)
        st.markdown("Timeline scrubber")
        frame_bank = lab_result.get("frame_bank", {})
        if frame_bank:
            target_frame = st.slider(
                "Frame timeline",
                min_value=1,
                max_value=max(1, int(s["processed_frames"])),
                value=1,
                key="video_lab_timeline_slider",
            )
            nk = _nearest_frame_key(frame_bank, target_frame)
            if nk:
                st.image(
                    frame_bank[nk],
                    caption=f"Timeline frame target={target_frame}, shown={nk}",
                    use_container_width=True,
                )
            options = ["- Select event -"] + [
                f"#{int(r.idx)} | frame {int(r.frame_no)} | {r.type} | {r.level}"
                for r in alerts_df.itertuples(index=False)
            ]
            picked = st.selectbox(
                "Jump to event frame", options, key="video_lab_event_jump"
            )
            if picked != "- Select event -":
                fn = int(picked.split("|")[1].replace("frame", "").strip())
                nek = _nearest_frame_key(frame_bank, fn)
                if nek:
                    st.image(
                        frame_bank[nek],
                        caption=f"Event frame target={fn}, shown={nek}",
                        use_container_width=True,
                    )
    else:
        st.info("No alerts detected in selected frame range.")

    out_path = lab_result.get("output_video_path")
    if out_path and Path(out_path).exists():
        with Path(out_path).open("rb") as f:
            st.download_button(
                "Download annotated output video",
                data=f.read(),
                file_name=Path(out_path).name,
                mime="video/mp4",
                use_container_width=True,
            )

st.markdown("<br>", unsafe_allow_html=True)

# ── Resolve data source: prefer live clip result over mock ─────────
_lab = st.session_state.video_lab_result
_live_rows = st.session_state.live_alert_rows

if _lab is not None and len(_lab["alerts"]):
    # Use real alerts from analyzed clip
    clip_df = _lab["alerts"].copy()
    # Map columns to match dashboard schema
    clip_df["time"] = datetime.now()
    clip_df["object"] = clip_df.get("classes", "object")
    clip_df["track_id"] = clip_df.get("track_ids", "?")
    clip_df["level"] = clip_df["level"] if "level" in clip_df.columns else "HIGH"
    dash_df = clip_df
    dash_src = "CLIP"
    n_tracks = int(
        _lab["summary"].get("processed_frames", 0) > 0
        and _lab["summary"].get("alerts_total", 0)
    )
elif _live_rows:
    dash_df = pd.DataFrame(_live_rows)
    dash_src = "CLIP"
    n_tracks = len(dash_df)
else:
    dash_df = df  # fallback mock
    dash_src = "DEMO"
    n_tracks = 3

# ── KPIs ──────────────────────────────────────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)
_s = _lab["summary"] if _lab else {}
for col, val, lbl, cls, clr in [
    (
        k1,
        _s.get(
            "collisions",
            (
                int((dash_df.get("level", "") == "CRITICAL").sum())
                if "level" in dash_df.columns
                else 0
            ),
        ),
        "💥 Collision Risks",
        "kpi r",
        "#e63946",
    ),
    (
        k2,
        _s.get(
            "speeding",
            (
                int((dash_df.get("type", "") == "SPEEDING").sum())
                if "type" in dash_df.columns
                else 0
            ),
        ),
        "⚡ Speeding Events",
        "kpi o",
        "#f4a261",
    ),
    (
        k3,
        _s.get(
            "zone_intrusions",
            (
                int((dash_df.get("type", "") == "ZONE_INTRUSION").sum())
                if "type" in dash_df.columns
                else 0
            ),
        ),
        "🚫 Zone Intrusions",
        "kpi o",
        "#e9c46a",
    ),
    (k4, _s.get("alerts_total", len(dash_df)), "📊 Total Alerts", "kpi t", "#2a9d8f"),
    (
        k5,
        _s.get("processed_frames", n_tracks),
        "🎞 Frames Processed" if _lab else "👁 Active Tracks",
        "kpi t",
        "#2a9d8f",
    ),
]:
    with col:
        st.markdown(
            f'<div class="{cls}"><div class="kval" style="color:{clr}">{val}</div>'
            f'<div class="klbl">{lbl}</div></div>',
            unsafe_allow_html=True,
        )

st.markdown("<br>", unsafe_allow_html=True)

# ── Camera + Alerts ───────────────────────────────────────────────
cc, cr = st.columns([3, 2])
with cc:
    st.markdown(
        f'<p class="sec">📹 {"Clip Playback" if _lab else "Live Camera Feed"}</p>',
        unsafe_allow_html=True,
    )
    if _lab is not None and _lab.get("frame_bank"):
        # Show frame scrubber from analyzed clip
        fb = _lab["frame_bank"]
        frame_keys = sorted(fb.keys())
        sel = st.select_slider(
            "Scrub clip frames",
            options=frame_keys,
            value=frame_keys[-1],
            key="dash_frame_scrub",
        )
        st.image(
            fb[sel],
            use_container_width=True,
            caption=f"Frame {sel} / {_lab['summary']['processed_frames']} · {dash_src}",
        )
    else:
        st.image(mock_frame(640, 360, st.session_state.fn), use_container_width=True)
        t1, t2, t3 = st.columns(3)
        with t1:
            st.toggle("Predictions", True)
        with t2:
            sh = st.toggle("Heatmap", False)
        with t3:
            if st.button("🔄 Next Frame"):
                st.session_state.fn += 20
                st.rerun()
        if sh:
            st.markdown('<p class="sec">🌡️ Risk Heatmap</p>', unsafe_allow_html=True)
            st.image(mock_heatmap(), use_container_width=True)

with cr:
    st.markdown(
        f'<p class="sec">🚨 {"Clip Alert Feed" if _lab else "Live Alert Feed"}</p>',
        unsafe_allow_html=True,
    )
    ICON = {"COLLISION": "💥", "SPEEDING": "⚡", "ZONE_INTRUSION": "🚫"}
    CLS = {"CRITICAL": "aC", "HIGH": "aH", "MEDIUM": "aM"}
    _alert_rows = (
        dash_df.head(10).to_dict("records")
        if "type" in dash_df.columns
        else df.head(10).to_dict("records")
    )
    for row in _alert_rows:
        typ = str(row.get("type", ""))
        lvl = str(row.get("level", ""))
        ic = ICON.get(typ, "⚠")
        cl = CLS.get(lvl, "aM")
        ts = str(row.get("time", ""))[:19]
        spd = (
            f" · {row['speed_kmh']} km/h"
            if float(row.get("speed_kmh", 0) or 0) > 0
            else ""
        )
        zn = (
            f" · {row['zone']}"
            if str(row.get("zone", "—")) not in ("—", "-", "")
            else ""
        )
        obj = str(row.get("object", row.get("classes", "obj")))
        tid = str(row.get("track_id", row.get("track_ids", "?")))
        st.markdown(
            f'<div class="aitem {cl}">{ic} <b>{typ}</b> · {obj}#{tid} · '
            f'<span style="color:#6b7a8d">{ts}</span>{spd}{zn}</div>',
            unsafe_allow_html=True,
        )

# ── Charts ────────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
ch1, ch2 = st.columns(2)
with ch1:
    st.markdown(
        f'<p class="sec">📈 {"Clip Alert Timeline" if _lab else "Alert Timeline"}</p>',
        unsafe_allow_html=True,
    )
    if _lab is not None and len(dash_df) and "type" in dash_df.columns:
        # Build per-frame timeline from clip alerts
        tl = dash_df.copy()
        tl["frame_bin"] = (tl["frame_no"].fillna(0).astype(int) // 30) * 30
        tl2 = tl.groupby(["frame_bin", "type"]).size().reset_index(name="count")
        fig = px.bar(
            tl2,
            x="frame_bin",
            y="count",
            color="type",
            labels={"frame_bin": "Frame"},
            color_discrete_map={
                "COLLISION": "#e63946",
                "SPEEDING": "#f4a261",
                "ZONE_INTRUSION": "#e9c46a",
            },
            template="plotly_dark",
        )
    else:
        tl = dash_df.copy()
        tl["min"] = pd.to_datetime(tl["time"]).dt.floor("5min")
        tl2 = tl.groupby(["min", "type"]).size().reset_index(name="count")
        fig = px.bar(
            tl2,
            x="min",
            y="count",
            color="type",
            color_discrete_map={
                "COLLISION": "#e63946",
                "SPEEDING": "#f4a261",
                "ZONE_INTRUSION": "#e9c46a",
            },
            template="plotly_dark",
        )
    fig.update_layout(
        plot_bgcolor="#0d1117",
        paper_bgcolor="#0d1117",
        font_color="#dce6f0",
        legend_title_text="",
        margin=dict(l=0, r=0, t=10, b=0),
        height=260,
    )
    st.plotly_chart(fig, use_container_width=True)

with ch2:
    st.markdown('<p class="sec">🗺️ Zone Distribution</p>', unsafe_allow_html=True)
    _zone_col = "zone" if "zone" in dash_df.columns else None
    zc = (
        dash_df[dash_df[_zone_col].astype(str).isin(["—", "-", "", "nan"]) == False][
            _zone_col
        ]
        .value_counts()
        .reset_index()
        if _zone_col
        else pd.DataFrame()
    )
    if len(zc):
        fig2 = px.pie(
            zc,
            values="count",
            names=_zone_col,
            hole=0.5,
            color_discrete_sequence=["#e63946", "#f4a261", "#2a9d8f", "#264653"],
            template="plotly_dark",
        )
        fig2.update_layout(
            plot_bgcolor="#0d1117",
            paper_bgcolor="#0d1117",
            font_color="#dce6f0",
            margin=dict(l=0, r=0, t=10, b=0),
            height=260,
        )
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.caption("No zone data available from clip yet.")

with st.expander("📋 Full Event Log"):
    cols = [
        c
        for c in ["time", "type", "level", "object", "track_id", "speed_kmh", "zone"]
        if c in df.columns
    ]
    d2 = df[cols].copy()
    d2["time"] = d2["time"].astype(str).str[:19]
    st.dataframe(d2, use_container_width=True, height=260)

with st.sidebar:
    st.markdown("### ⚙️ Config")
    st.slider("Speed Limit (km/h)", 5, 30, 10)
    st.slider("Alert Cooldown (s)", 1, 30, 5)
    st.slider("Collision Threshold", 20, 200, 80)
    st.markdown("---")
    st.markdown("**Active Zones**")
    st.checkbox("โซนเครื่องจักร A", True)
    st.checkbox("ทางแยกหลัก", True)
    st.markdown("---")
    st.download_button(
        "📥 Export CSV",
        df.to_csv(index=False).encode(),
        datetime.now().strftime("sentinel_%Y%m%d_%H%M") + ".csv",
        "text/csv",
        use_container_width=True,
    )
    st.caption("CCTV Predictive Sentinel v1.0\nDENSO Hackathon 2026")
