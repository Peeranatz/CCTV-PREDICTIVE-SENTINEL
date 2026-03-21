from __future__ import annotations
from dataclasses import dataclass, field
from itertools import combinations
from typing import Dict, List, Optional, Tuple
import cv2, numpy as np
from loguru import logger
from src.detection.tracker import TrackedObject
from src.prediction.trajectory import PredictedPath
from src.utils.config import ZoneConfig


@dataclass
class AlertEvent:
    alert_type: str; track_ids: List[int]; class_names: List[str]
    risk_level: str; description: str; location_px: Tuple[float,float]
    zone_name: str=""; speed_kmh: float=0.
    time_to_event_sec: Optional[float]=None


class RiskEngine:
    def __init__(self, collision_threshold_px=80., zones=None, fps=30.):
        self.threshold=collision_threshold_px; self.fps=fps
        self.zones=zones or []
        self._polys=[(z,np.array(z.polygon,dtype=np.float32)) for z in self.zones]

    def evaluate(self, tracks: List[TrackedObject],
                 paths: Dict[int,PredictedPath]) -> Tuple[List[AlertEvent],List[TrackedObject]]:
        alerts=[]; track_map={t.track_id:t for t in tracks}

        # 1. Speeding
        for t in tracks:
            if t.is_speeding:
                alerts.append(AlertEvent("SPEEDING",[t.track_id],[t.class_name],"HIGH",
                    f"⚡ {t.class_name} #{t.track_id} วิ่งเร็ว {t.speed_kmh:.1f} km/h",
                    t.center, speed_kmh=t.speed_kmh))

        # 2. Collision
        ids=[tid for tid in paths if tid in track_map]
        for a,b in combinations(ids,2):
            fi,_=self._close_frame(paths[a].points, paths[b].points)
            if fi is not None:
                tte=fi/self.fps
                track_map[a].collision_risk=True; track_map[a].collision_with_id=b
                track_map[b].collision_risk=True; track_map[b].collision_with_id=a
                col_pt=paths[a].points[min(fi,len(paths[a].points)-1)]
                na=track_map[a].class_name; nb=track_map[b].class_name
                alerts.append(AlertEvent("COLLISION",[a,b],[na,nb],"CRITICAL",
                    f"💥 เสี่ยงชน! {na}#{a} ↔ {nb}#{b} ใน {tte:.1f}s",
                    col_pt, time_to_event_sec=tte))

        # 3. Zone
        for tid,path in paths.items():
            t=track_map.get(tid)
            if not t: continue
            for zone,poly in self._polys:
                fi=self._zone_entry(path.points, poly)
                if fi is not None:
                    tte=fi/self.fps; loc=path.points[min(fi,len(path.points)-1)]
                    t.is_in_zone=True; t.zone_name=zone.name
                    alerts.append(AlertEvent("ZONE_INTRUSION",[tid],[t.class_name],
                        zone.risk_level,
                        f'🚫 {t.class_name}#{tid} เข้า "{zone.name}" ใน {tte:.1f}s',
                        loc, zone_name=zone.name, time_to_event_sec=tte))

        return alerts, tracks

    def _close_frame(self, a, b) -> Tuple[Optional[int],float]:
        mn=float("inf"); fi=None
        for i in range(min(len(a),len(b))):
            d=np.hypot(a[i][0]-b[i][0],a[i][1]-b[i][1])
            if d<mn: mn=d
            if d<self.threshold and fi is None: fi=i
        return fi, mn

    def _zone_entry(self, pts, poly) -> Optional[int]:
        for i,(x,y) in enumerate(pts):
            if cv2.pointPolygonTest(poly,(float(x),float(y)),False)>=0: return i
        return None