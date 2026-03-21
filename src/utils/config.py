from __future__ import annotations
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Optional
import yaml

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOT_DIR    = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT_DIR / "config" / "settings.yaml"


@dataclass
class CameraConfig:
    source: Any = 0
    width: int = 1280
    height: int = 720
    fps: int = 30
    reconnect_attempts: int = 5

@dataclass
class ModelConfig:
    weights: str = "yolov8n.pt"
    confidence: float = 0.45
    iou: float = 0.50
    device: str = "cpu"
    classes: List[int] = field(default_factory=lambda: [0, 2, 7, 67])
    imgsz: int = 640

@dataclass
class TrackingConfig:
    max_age: int = 30
    min_hits: int = 2
    iou_threshold: float = 0.3

@dataclass
class SpeedConfig:
    pixels_per_meter: float = 50.0
    speed_limit_kmh: float = 10.0
    smoothing_frames: int = 10
    min_speed_threshold: float = 0.5

@dataclass
class PredictionConfig:
    lookahead_seconds: float = 3.0
    collision_threshold_px: float = 80.0
    kalman_process_noise: float = 0.1
    kalman_measurement_noise: float = 10.0

@dataclass
class ZoneConfig:
    name: str = ""
    color: List[int] = field(default_factory=lambda: [0, 0, 255])
    risk_level: str = "HIGH"
    polygon: List[List[int]] = field(default_factory=list)

    def as_numpy(self):
        import numpy as np
        return np.array(self.polygon, dtype=np.float32)

@dataclass
class AlertConfig:
    cooldown_seconds: float = 5.0
    min_confidence_for_alert: float = 0.6
    line_notify_token: str = ""
    mqtt_enabled: bool = False
    mqtt_broker: str = "localhost"
    mqtt_port: int = 1883
    mqtt_topic_alert: str = "sentinel/alert"
    mqtt_topic_status: str = "sentinel/status"

@dataclass
class DashboardConfig:
    host: str = "0.0.0.0"
    port: int = 8501
    max_events_display: int = 200
    heatmap_blur: int = 31
    auto_refresh_sec: int = 1

@dataclass
class DatabaseConfig:
    url: str = "sqlite:///data/sentinel_events.db"
    echo: bool = False

@dataclass
class LoggingConfig:
    level: str = "INFO"
    file: str = "logs/sentinel.log"
    rotation: str = "10 MB"
    retention: str = "7 days"


@dataclass
class AppConfig:
    camera:     CameraConfig     = field(default_factory=CameraConfig)
    model:      ModelConfig      = field(default_factory=ModelConfig)
    tracking:   TrackingConfig   = field(default_factory=TrackingConfig)
    speed:      SpeedConfig      = field(default_factory=SpeedConfig)
    prediction: PredictionConfig = field(default_factory=PredictionConfig)
    zones:      List[ZoneConfig] = field(default_factory=list)
    alerts:     AlertConfig      = field(default_factory=AlertConfig)
    dashboard:  DashboardConfig  = field(default_factory=DashboardConfig)
    database:   DatabaseConfig   = field(default_factory=DatabaseConfig)
    logging:    LoggingConfig    = field(default_factory=LoggingConfig)

    @classmethod
    def from_yaml(cls, path: str | Path = CONFIG_PATH) -> "AppConfig":
        with open(path, "r", encoding="utf-8") as f:
            raw: dict = yaml.safe_load(f)
        cam_src = os.getenv("SENTINEL_CAMERA_SOURCE")
        cam_raw = raw.get("camera", {})
        if cam_src is not None:
            try:    cam_raw["source"] = int(cam_src)
            except: cam_raw["source"] = cam_src
        zones = [ZoneConfig(**z) for z in raw.get("zones", [])]
        return cls(
            camera     = CameraConfig(**cam_raw),
            model      = ModelConfig(**raw.get("model", {})),
            tracking   = TrackingConfig(**raw.get("tracking", {})),
            speed      = SpeedConfig(**raw.get("speed", {})),
            prediction = PredictionConfig(**raw.get("prediction", {})),
            zones      = zones,
            alerts     = AlertConfig(**raw.get("alerts", {})),
            dashboard  = DashboardConfig(**raw.get("dashboard", {})),
            database   = DatabaseConfig(**raw.get("database", {})),
            logging    = LoggingConfig(**raw.get("logging", {})),
        )

_config: Optional[AppConfig] = None

def get_config(path: str | Path = CONFIG_PATH) -> AppConfig:
    global _config
    if _config is None:
        _config = AppConfig.from_yaml(path)
    return _config