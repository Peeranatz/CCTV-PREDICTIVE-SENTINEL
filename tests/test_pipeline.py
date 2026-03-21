import sys
from pathlib import Path
import numpy as np
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def test_config(): 
    from src.utils.config import AppConfig
    cfg=AppConfig.from_yaml(ROOT/"config"/"settings.yaml")
    assert cfg.camera.fps>0 and cfg.model.confidence>0

def test_zones():
    from src.utils.config import AppConfig
    cfg=AppConfig.from_yaml(ROOT/"config"/"settings.yaml")
    assert all(len(z.polygon)>=3 for z in cfg.zones)

def test_detection_props():
    from src.detection.detector import Detection
    d=Detection(100,100,200,300,0.9,0,"person")
    assert d.cx==150 and d.cy==200

def test_tracker_mock():
    from src.detection.tracker import MultiObjectTracker
    t=MultiObjectTracker(None,fps=30)
    tracks=t.update(np.zeros((720,1280,3),dtype=np.uint8))
    assert len(tracks)>0

def test_speed_still():
    from src.detection.tracker import TrackedObject
    from src.prediction.speed_estimator import SpeedEstimator
    t=TrackedObject(1,"person",0)
    for _ in range(15): t.pos_history.append((200.,300.))
    SpeedEstimator(50,30).update([t]); assert t.speed_kmh==0.

def test_speed_moving():
    from src.detection.tracker import TrackedObject
    from src.prediction.speed_estimator import SpeedEstimator
    t=TrackedObject(2,"forklift",67)
    for i in range(15): t.pos_history.append((100.+i*5,300.))
    SpeedEstimator(50,30,speed_limit_kmh=10).update([t]); assert t.speed_kmh>0

def test_speeding_flag():
    from src.detection.tracker import TrackedObject
    from src.prediction.speed_estimator import SpeedEstimator
    t=TrackedObject(3,"car",2)
    for i in range(20): t.pos_history.append((i*30.,200.))
    SpeedEstimator(50,30,speed_limit_kmh=5).update([t]); assert t.is_speeding

def test_trajectory():
    from src.prediction.trajectory import TrajectoryPredictor
    tp=TrajectoryPredictor(2.,30)
    for i in range(10): path=tp.update_and_predict(1,float(100+i*3),200.)
    assert len(path.points)>0

def test_collision():
    from src.detection.tracker import TrackedObject
    from src.prediction.trajectory import PredictedPath
    from src.prediction.risk_engine import RiskEngine
    t1=TrackedObject(1,"person",0); t2=TrackedObject(2,"forklift",67)
    p1=PredictedPath(1,[(300+i,300) for i in range(0,90,3)])
    p2=PredictedPath(2,[(300-i,300) for i in range(0,90,3)])
    alerts,_=RiskEngine(50).evaluate([t1,t2],{1:p1,2:p2})
    assert any(a.alert_type=="COLLISION" for a in alerts)

def test_cooldown():
    from src.prediction.risk_engine import AlertEvent
    from src.alert.rule_engine import RuleEngine
    eng=RuleEngine(cooldown_seconds=60)
    a=AlertEvent("SPEEDING",[1],["forklift"],"HIGH","fast",(0,0))
    assert len(eng.process([a]))==1 and len(eng.process([a]))==0

def test_visualizer():
    from src.detection.tracker import TrackedObject
    from src.prediction.trajectory import PredictedPath
    from src.utils.visualizer import SceneVisualizer
    frame=np.zeros((720,1280,3),dtype=np.uint8)
    t=TrackedObject(1,"person",0); t.x1,t.y1,t.x2,t.y2=100,150,180,350
    t.pos_history.extend([(140,250),(142,252)])
    viz=SceneVisualizer(1280,720)
    out=viz.draw(frame,[t],{1:PredictedPath(1,[(150+i,260+i) for i in range(30)])}, [])
    assert out.shape==(720,1280,3) and not np.array_equal(out,frame)