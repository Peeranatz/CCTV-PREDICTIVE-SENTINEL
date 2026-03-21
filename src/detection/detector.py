from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional
import numpy as np
from loguru import logger

try:
    from ultralytics import YOLO
    _YOLO_OK = True
except ImportError:
    _YOLO_OK = False

CLASS_NAMES: dict[int, str] = {0:"person", 2:"car", 7:"truck", 67:"forklift"}
CLASS_COLORS: dict[str, tuple] = {
    "person":  (233,180,86), "car":(115,158,0),
    "truck":   (0,159,230),  "forklift":(0,94,213), "unknown":(167,121,204),
}

@dataclass
class Detection:
    x1:float; y1:float; x2:float; y2:float
    confidence:float; class_id:int; class_name:str

    @property
    def cx(self): return (self.x1+self.x2)/2
    @property
    def cy(self): return (self.y1+self.y2)/2
    @property
    def center(self): return (self.cx, self.cy)
    @property
    def w(self): return self.x2-self.x1
    @property
    def h(self): return self.y2-self.y1


def get_color(class_name: str) -> tuple:
    r,g,b = CLASS_COLORS.get(class_name, CLASS_COLORS["unknown"])
    return (b, g, r)  # RGB→BGR


class ObjectDetector:
    def __init__(self, weights="yolov8n.pt", confidence=0.45, iou=0.50,
                 device="cpu", classes=None, imgsz=640):
        self.weights=weights; self.confidence=confidence; self.iou=iou
        self.device=device; self.classes=classes or [0,2,7,67]; self.imgsz=imgsz
        self.model = None
        if _YOLO_OK:
            try:
                self.model = YOLO(weights)
                logger.success(f"YOLOv8: {weights} | device={device}")
            except Exception as e:
                logger.warning(f"YOLOv8 load failed ({e}) — mock mode")
        else:
            logger.warning("ultralytics not installed — mock mode")

    def detect(self, frame: np.ndarray) -> List[Detection]:
        if self.model is None: return self._mock(frame)
        try:
            results = self.model(frame, conf=self.confidence, iou=self.iou,
                                 classes=self.classes, device=self.device,
                                 imgsz=self.imgsz, verbose=False)
            out = []
            for r in results:
                if r.boxes is None: continue
                for box in r.boxes:
                    x1,y1,x2,y2 = box.xyxy[0].tolist()
                    cid = int(box.cls[0])
                    out.append(Detection(x1=x1,y1=y1,x2=x2,y2=y2,
                        confidence=float(box.conf[0]),
                        class_id=cid, class_name=CLASS_NAMES.get(cid,"unknown")))
            return out
        except Exception as e:
            logger.error(f"Detect error: {e}"); return []

    def _mock(self, frame: np.ndarray) -> List[Detection]:
        h, w = frame.shape[:2]
        return [
            Detection(w*.06,h*.15,w*.20,h*.75, 0.91,0,"person"),
            Detection(w*.40,h*.25,w*.65,h*.65, 0.83,67,"forklift"),
        ]