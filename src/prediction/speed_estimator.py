from __future__ import annotations
from collections import deque
from typing import Dict, List, Tuple
import numpy as np
from src.detection.tracker import TrackedObject


class SpeedEstimator:
    def __init__(self, pixels_per_meter=50., fps=30., smoothing_frames=10,
                 speed_limit_kmh=10., min_speed=0.5):
        self.ppm=pixels_per_meter; self.fps=fps; self.n=smoothing_frames
        self.limit=speed_limit_kmh; self.min=min_speed
        self._hist: Dict[int,deque] = {}

    def update(self, tracks: List[TrackedObject]):
        for t in tracks:
            spd = self._calc(t)
            t.speed_kmh = spd; t.is_speeding = spd > self.limit

    def velocity_vector(self, track: TrackedObject, look_back=5) -> Tuple[float,float]:
        h = list(track.pos_history)
        if len(h)<2: return (0.,0.)
        n=min(look_back,len(h)-1); seg=h[-n-1:]
        vx=[seg[i][0]-seg[i-1][0] for i in range(1,len(seg))]
        vy=[seg[i][1]-seg[i-1][1] for i in range(1,len(seg))]
        return (float(np.mean(vx)), float(np.mean(vy)))

    def _calc(self, t: TrackedObject) -> float:
        h=list(t.pos_history)
        if len(h)<2: return 0.
        recent=h[-min(self.n,len(h)):]
        disps=[np.hypot(recent[i][0]-recent[i-1][0],recent[i][1]-recent[i-1][1])
               for i in range(1,len(recent))]
        spd = float(np.mean(disps)) / self.ppm * self.fps * 3.6
        tid=t.track_id
        if tid not in self._hist: self._hist[tid]=deque(maxlen=self.n)
        self._hist[tid].append(spd)
        smoothed = float(np.mean(self._hist[tid]))
        return smoothed if smoothed > self.min else 0.

    def cleanup(self, track_id: int):
        self._hist.pop(track_id, None)