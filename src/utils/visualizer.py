from __future__ import annotations
from typing import Dict, List, Optional, Tuple
import cv2, numpy as np
from src.detection.detector import get_color
from src.detection.tracker import TrackedObject
from src.prediction.risk_engine import AlertEvent
from src.prediction.trajectory import PredictedPath
from src.utils.config import ZoneConfig

C_SPEED=(0,165,255); C_ZONE=(0,0,255); C_CRIT=(30,30,220)
C_PRED=(60,200,200); C_WHITE=(255,255,255)

def _tc(t: TrackedObject):
    if t.collision_risk: return C_CRIT
    if t.is_in_zone:     return C_ZONE
    if t.is_speeding:    return C_SPEED
    return get_color(t.class_name)


class SceneVisualizer:
    def __init__(self, W=1280, H=720, zones=None):
        self.W=W; self.H=H; self.zones=zones or []
        self._heat=np.zeros((H,W),dtype=np.float32)

    def draw(self, frame, tracks, paths, alerts,
             show_zones=True, show_trails=True, show_preds=True,
             show_boxes=True, show_banner=True, show_hud=True):
        c=frame.copy()
        if show_zones:  c=self._draw_zones(c)
        if show_preds:  c=self._draw_preds(c, paths)
        if show_trails: c=self._draw_trails(c, tracks)
        if show_boxes:  c=self._draw_boxes(c, tracks)
        if show_banner and alerts: c=self._draw_banner(c, alerts)
        if show_hud:    c=self._draw_hud(c, tracks, alerts)
        self._update_heat(tracks)
        return c

    def _draw_zones(self, c):
        for z in self.zones:
            pts=np.array(z.polygon,dtype=np.int32); col=tuple(z.color)
            ov=c.copy(); cv2.fillPoly(ov,[pts],col)
            cv2.addWeighted(ov,0.18,c,0.82,0,c)
            cv2.polylines(c,[pts],True,col,2,cv2.LINE_AA)
            cx=int(np.mean(pts[:,0])); cy=int(np.mean(pts[:,1]))
            cv2.putText(c,z.name,(cx-40,cy),cv2.FONT_HERSHEY_SIMPLEX,.55,col,2,cv2.LINE_AA)
        return c

    def _draw_preds(self, c, paths):
        for path in paths.values():
            pts=[(int(x),int(y)) for x,y in path.points]
            if len(pts)<2: continue
            for i in range(0,len(pts)-1,3):
                cv2.line(c,pts[i],pts[min(i+2,len(pts)-1)],C_PRED,1,cv2.LINE_AA)
            cv2.circle(c,pts[-1],7,C_PRED,2)
        return c

    def _draw_trails(self, c, tracks):
        for t in tracks:
            h=list(t.pos_history)
            if len(h)<2: continue
            col=_tc(t)
            for i in range(1,len(h)):
                a=i/len(h); tc=tuple(int(v*a*.7) for v in col)
                cv2.line(c,(int(h[i-1][0]),int(h[i-1][1])),(int(h[i][0]),int(h[i][1])),tc,2,cv2.LINE_AA)
        return c

    def _draw_boxes(self, c, tracks):
        F=cv2.FONT_HERSHEY_SIMPLEX
        for t in tracks:
            col=_tc(t); th=3 if t.risk_level!="NORMAL" else 2
            x1,y1,x2,y2=int(t.x1),int(t.y1),int(t.x2),int(t.y2)
            cv2.rectangle(c,(x1,y1),(x2,y2),col,th)
            if t.collision_risk:
                ov=c.copy(); cv2.rectangle(ov,(x1,y1),(x2,y2),C_CRIT,-1)
                cv2.addWeighted(ov,0.12,c,0.88,0,c)
            cv2.circle(c,(int(t.cx),int(t.cy)),4,col,-1)
            lbl=f"{t.class_name}#{t.track_id} {t.speed_kmh:.1f}km/h"
            if t.is_speeding:    lbl+=" SPEED!"
            if t.collision_risk: lbl+=" COLL!"
            if t.is_in_zone:     lbl+=f" {t.zone_name[:8]}"
            (lw,lh),bl=cv2.getTextSize(lbl,F,.52,1); ly=max(y1-6,lh+4)
            cv2.rectangle(c,(x1-1,ly-lh-bl-2),(x1+lw+2,ly+bl),col,-1)
            cv2.putText(c,lbl,(x1,ly-bl),F,.52,C_WHITE,1,cv2.LINE_AA)
        return c

    def _draw_banner(self, c, alerts):
        top=[a for a in alerts if a.risk_level=="CRITICAL"]
        a=top[0] if top else alerts[0]
        ov=c.copy(); cv2.rectangle(ov,(0,0),(c.shape[1],46),(20,20,180),-1)
        cv2.addWeighted(ov,.85,c,.15,0,c)
        txt=a.description+( f"  (+{len(alerts)-1} more)" if len(alerts)>1 else "")
        cv2.putText(c,txt,(12,32),cv2.FONT_HERSHEY_SIMPLEX,.68,C_WHITE,2,cv2.LINE_AA)
        return c

    def _draw_hud(self, c, tracks, alerts):
        lines=[f"Tracks:{len(tracks)}",f"Alerts:{len(alerts)}",
               f"Collis:{sum(1 for t in tracks if t.collision_risk)}",
               f"Speed :{sum(1 for t in tracks if t.is_speeding)}"]
        x=c.shape[1]-180
        for i,ln in enumerate(lines):
            y=c.shape[0]-120+i*28
            col=(60,60,230) if i>=2 and int(ln.split(":")[1])>0 else C_WHITE
            cv2.putText(c,ln,(x,y),cv2.FONT_HERSHEY_SIMPLEX,.6,col,2,cv2.LINE_AA)
        return c

    def _update_heat(self, tracks):
        for t in tracks:
            if t.risk_level!="NORMAL":
                cx,cy=int(t.cx),int(t.cy)
                if 0<=cy<self.H and 0<=cx<self.W: self._heat[cy,cx]+=1.

    def heatmap_frame(self, blur=31):
        if self._heat.max()==0: return np.zeros((self.H,self.W,3),dtype=np.uint8)
        norm=cv2.normalize(self._heat,None,0,255,cv2.NORM_MINMAX).astype(np.uint8)
        blr=cv2.GaussianBlur(norm,(blur|1,blur|1),0)
        return cv2.applyColorMap(blr,cv2.COLORMAP_JET)

    def reset_heatmap(self): self._heat[:]=0