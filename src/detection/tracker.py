from __future__ import annotations
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Tuple
import numpy as np
from loguru import logger
from src.detection.detector import CLASS_NAMES, Detection


@dataclass
class TrackedObject:
    track_id: int; class_name: str; class_id: int
    x1:float=0.; y1:float=0.; x2:float=0.; y2:float=0.; confidence:float=0.
    pos_history: Deque[Tuple[float,float]] = field(default_factory=lambda: deque(maxlen=30))
    speed_kmh:float=0.; is_speeding:bool=False
    is_in_zone:bool=False; zone_name:str=""
    collision_risk:bool=False; collision_with_id:Optional[int]=None
    age:int=0; frames_since_update:int=0

    @property
    def cx(self): return (self.x1+self.x2)/2
    @property
    def cy(self): return (self.y1+self.y2)/2
    @property
    def center(self): return (self.cx, self.cy)
    @property
    def risk_level(self):
        if self.collision_risk: return "CRITICAL"
        if self.is_in_zone or self.is_speeding: return "HIGH"
        return "NORMAL"

    def update_from_detection(self, det: Detection):
        self.x1,self.y1,self.x2,self.y2 = det.x1,det.y1,det.x2,det.y2
        self.confidence = det.confidence
        self.pos_history.append((self.cx, self.cy))
        self.age += 1; self.frames_since_update = 0

    def reset_risk(self):
        self.collision_risk=False; self.collision_with_id=None
        self.is_in_zone=False; self.zone_name=""


class MultiObjectTracker:
    def __init__(self, model, max_age=30, fps=30.0):
        self.model=model; self.max_age=max_age; self.fps=fps
        self.tracks: Dict[int,TrackedObject] = {}
        self.frame_idx = 0
        self.used_mock_last_frame = False
        self.mock_fallback_count = 0

    def update(self, frame, confidence=0.45, iou=0.50,
               classes=None, device="cpu", imgsz=640) -> List[TrackedObject]:
        self.frame_idx += 1
        if self.model:
            active = self._run_bytetrack(frame,confidence,iou,classes,device,imgsz)
        else:
            self.used_mock_last_frame = True
            active = self._mock_update()
        stale = [tid for tid,t in self.tracks.items()
                 if self.frame_idx-t.age > self.max_age and tid not in active]
        for tid in stale: del self.tracks[tid]
        for t in self.tracks.values(): t.reset_risk()
        return [self.tracks[tid] for tid in active if tid in self.tracks]

    def _run_bytetrack(self, frame, confidence, iou, classes, device, imgsz) -> set:
        try:
            results = self.model.track(frame, conf=confidence, iou=iou,
                classes=classes, device=device, imgsz=imgsz,
                persist=True, tracker="bytetrack.yaml", verbose=False)
            self.used_mock_last_frame = False
        except Exception as e:
            self.used_mock_last_frame = True
            self.mock_fallback_count += 1
            logger.warning(f"ByteTrack error: {e}")
            return self._mock_update()
        active = set()
        for r in results:
            if r.boxes is None or r.boxes.id is None: continue
            for box in r.boxes:
                tid = int(box.id[0]); cid = int(box.cls[0])
                x1,y1,x2,y2 = box.xyxy[0].tolist()
                det = Detection(x1,y1,x2,y2,float(box.conf[0]),
                                cid,CLASS_NAMES.get(cid,"unknown"))
                if tid not in self.tracks:
                    self.tracks[tid] = TrackedObject(tid,det.class_name,cid)
                self.tracks[tid].update_from_detection(det)
                active.add(tid)
        return active

    def _mock_update(self) -> set:
        n=self.frame_idx; w,h=1280,720
        specs = [
            (1,"person",  lambda n:(100+n*3)%w, 360, 35,90, 0.92),
            (2,"forklift",lambda n:max(80,w-200-n*5), 400, 70,60, 0.87),
        ]
        active = set()
        for tid,cname,xfn,y,hw,hh,conf in specs:
            cx=float(xfn(n))
            det = Detection(cx-hw,y-hh,cx+hw,y+hh,conf,
                            0 if cname=="person" else 67,cname)
            if tid not in self.tracks:
                self.tracks[tid] = TrackedObject(tid,cname,det.class_id)
            self.tracks[tid].update_from_detection(det)
            active.add(tid)
        return active