"""
main.py — CCTV Predictive Sentinel
Usage:
  python main.py                    # webcam
  python main.py --source video.mp4
  python main.py --demo             # no GPU needed
"""
from __future__ import annotations
import argparse, sys, time
from pathlib import Path
import cv2, numpy as np
from loguru import logger

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.utils.config     import AppConfig
from src.utils.logger     import setup_logger
from src.utils.camera     import CameraSource
from src.utils.database   import EventDatabase
from src.utils.visualizer import SceneVisualizer
from src.detection.tracker           import MultiObjectTracker
from src.prediction.speed_estimator  import SpeedEstimator
from src.prediction.trajectory       import TrajectoryPredictor
from src.prediction.risk_engine      import RiskEngine
from src.alert.rule_engine           import RuleEngine


class SentinelPipeline:
    def __init__(self, cfg: AppConfig, demo=False):
        self.cfg=cfg; self.demo=demo
        setup_logger(cfg.logging.level, cfg.logging.file,
                     cfg.logging.rotation, cfg.logging.retention)
        logger.info("="*50)
        logger.info("  CCTV PREDICTIVE SENTINEL — starting")
        logger.info("="*50)

        self._yolo=None
        if not demo:
            try:
                from ultralytics import YOLO
                self._yolo=YOLO(cfg.model.weights)
                logger.success(f"YOLOv8: {cfg.model.weights}")
            except Exception as e:
                logger.warning(f"YOLOv8 unavailable ({e}) — mock mode")

        self.camera   =CameraSource(cfg.camera.source,cfg.camera.width,
                                    cfg.camera.height,cfg.camera.fps,
                                    cfg.camera.reconnect_attempts)
        self.tracker  =MultiObjectTracker(self._yolo,cfg.tracking.max_age,cfg.camera.fps)
        self.speed_est=SpeedEstimator(cfg.speed.pixels_per_meter,cfg.camera.fps,
                                      cfg.speed.smoothing_frames,cfg.speed.speed_limit_kmh,
                                      cfg.speed.min_speed_threshold)
        self.traj_pred=TrajectoryPredictor(cfg.prediction.lookahead_seconds,cfg.camera.fps,
                                           cfg.prediction.kalman_process_noise,
                                           cfg.prediction.kalman_measurement_noise)
        self.risk_eng =RiskEngine(cfg.prediction.collision_threshold_px,cfg.zones,cfg.camera.fps)
        self.rule_eng =RuleEngine(cfg.alerts.cooldown_seconds,cfg.alerts.line_notify_token,
                                  cfg.alerts.mqtt_enabled,cfg.alerts.mqtt_broker,
                                  cfg.alerts.mqtt_port,cfg.alerts.mqtt_topic_alert)
        self.db       =EventDatabase(cfg.database.url,cfg.database.echo)
        self.viz      =None
        self._fn=0; self._t0=time.time()

    def process(self, frame):
        self._fn+=1
        if self.viz is None:
            h,w=frame.shape[:2]
            self.viz=SceneVisualizer(w,h,self.cfg.zones)
        tracks=self.tracker.update(frame,self.cfg.model.confidence,self.cfg.model.iou,
                                   self.cfg.model.classes,self.cfg.model.device,self.cfg.model.imgsz)
        self.speed_est.update(tracks)
        paths={t.track_id:self.traj_pred.update_and_predict(t.track_id,t.cx,t.cy) for t in tracks}
        raw,tracks=self.risk_eng.evaluate(tracks,paths)
        fired=self.rule_eng.process(raw)
        for a in fired: self.db.save_alert(a)
        out=self.viz.draw(frame,tracks,paths,raw)
        elapsed=time.time()-self._t0
        cv2.putText(out,f"FPS {self._fn/elapsed:.1f}",(10,out.shape[0]-12),
                    cv2.FONT_HERSHEY_SIMPLEX,.55,(160,160,160),1)
        return out, fired

    def run(self):
        logger.info(f"Source:{self.cfg.camera.source} | Q=quit H=heatmap S=screenshot")
        if not self.camera.open(): logger.error("Cannot open camera"); return
        show_heat=False
        try:
            while True:
                ret,frame=self.camera.read()
                if not ret: logger.info("Stream ended"); break
                out,_=self.process(frame)
                display=(self.viz.heatmap_frame(self.cfg.dashboard.heatmap_blur)
                         if show_heat and self.viz else out)
                cv2.imshow("CCTV Predictive Sentinel",display)
                key=cv2.waitKey(1)&0xFF
                if   key==ord('q'): break
                elif key==ord('h'): show_heat=not show_heat
                elif key==ord('s'):
                    fn=f"screenshots/frame_{self._fn:06d}.jpg"
                    Path("screenshots").mkdir(exist_ok=True)
                    cv2.imwrite(fn,display); logger.info(f"Screenshot: {fn}")
        except KeyboardInterrupt: logger.info("Ctrl-C")
        finally:
            self.camera.release(); cv2.destroyAllWindows()
            e=time.time()-self._t0
            logger.info(f"Done: {self._fn} frames / {e:.1f}s / "
                        f"{self._fn/max(e,1):.1f}fps / alerts:{self.rule_eng.total}")


def _parse():
    p=argparse.ArgumentParser()
    p.add_argument("--source",default=None)
    p.add_argument("--demo",action="store_true")
    p.add_argument("--config",default="config/settings.yaml")
    return p.parse_args()

if __name__=="__main__":
    args=_parse(); cfg=AppConfig.from_yaml(args.config)
    if args.source is not None:
        try: cfg.camera.source=int(args.source)
        except: cfg.camera.source=args.source
    for d in ("data","logs","screenshots"): Path(d).mkdir(exist_ok=True)
    SentinelPipeline(cfg,demo=args.demo).run()