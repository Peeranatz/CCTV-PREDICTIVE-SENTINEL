from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

try:
    from filterpy.kalman import KalmanFilter as _KF
    _FP = True
except ImportError:
    _FP = False


class _TrackKF:
    def __init__(self, pn=0.1, mn=10.):
        if _FP:
            kf=_KF(dim_x=4,dim_z=2)
            kf.F=np.array([[1,0,1,0],[0,1,0,1],[0,0,1,0],[0,0,0,1]],float)
            kf.H=np.array([[1,0,0,0],[0,1,0,0]],float)
            kf.R=np.eye(2)*mn; kf.Q=np.eye(4)*pn
            kf.P=np.eye(4)*100; kf.x=np.zeros((4,1))
            self._kf=kf
        else:
            self._F=np.array([[1,0,1,0],[0,1,0,1],[0,0,1,0],[0,0,0,1]],float)
            self._H=np.array([[1,0,0,0],[0,1,0,0]],float)
            self._R=np.eye(2)*mn; self._Q=np.eye(4)*pn
            self._P=np.eye(4)*100; self._x=np.zeros((4,1)); self._kf=None
        self._init=False

    def update(self, x:float, y:float):
        z=np.array([[x],[y]])
        if not self._init:
            if self._kf: self._kf.x[:2]=z
            else: self._x[:2]=z
            self._init=True; return
        if self._kf:
            self._kf.predict(); self._kf.update(z)
        else:
            self._x=self._F@self._x; self._P=self._F@self._P@self._F.T+self._Q
            S=self._H@self._P@self._H.T+self._R; K=self._P@self._H.T@np.linalg.inv(S)
            self._x=self._x+K@(z-self._H@self._x); self._P=(np.eye(4)-K@self._H)@self._P

    def predict_steps(self, n:int) -> List[Tuple[float,float]]:
        if not self._init: return []
        x=(self._kf.x if self._kf else self._x).copy()
        F=self._kf.F if self._kf else self._F
        points: List[Tuple[float, float]] = []
        for _ in range(n):
            x = F @ x
            points.append((float(x[0, 0]), float(x[1, 0])))
        return points

    @property
    def velocity(self) -> Tuple[float,float]:
        x=self._kf.x if self._kf else self._x
        return (float(x[2]),float(x[3])) if self._init else (0.,0.)


@dataclass
class PredictedPath:
    track_id: int
    points: List[Tuple[float,float]] = field(default_factory=list)
    lookahead_frames: int = 0


class TrajectoryPredictor:
    def __init__(self, lookahead_seconds=3., fps=30., proc_noise=0.1, meas_noise=10.):
        self.fps=fps
        self.lookahead_frames=max(1,int(lookahead_seconds*fps))
        self.pn=proc_noise; self.mn=meas_noise
        self._filters: Dict[int,_TrackKF] = {}

    def update_and_predict(self, track_id:int, cx:float, cy:float) -> PredictedPath:
        if track_id not in self._filters:
            self._filters[track_id] = _TrackKF(self.pn, self.mn)
        kf=self._filters[track_id]
        kf.update(cx, cy)
        return PredictedPath(track_id=track_id,
                             points=kf.predict_steps(self.lookahead_frames),
                             lookahead_frames=self.lookahead_frames)

    def remove(self, track_id:int): self._filters.pop(track_id,None)

    def velocity(self, track_id:int) -> Tuple[float,float]:
        kf=self._filters.get(track_id)
        return kf.velocity if kf else (0.,0.)