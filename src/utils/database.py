from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from loguru import logger

try:
    from sqlalchemy import Column, DateTime, Float, Integer, String, Text, create_engine, desc
    from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
    SA_OK = True
except ImportError:
    SA_OK = False
    logger.warning("SQLAlchemy not installed — DB logging disabled")

if SA_OK:
    class Base(DeclarativeBase): pass

    class AlertRecord(Base):
        __tablename__ = "alert_events"
        id          = Column(Integer, primary_key=True, autoincrement=True)
        timestamp   = Column(DateTime, default=datetime.utcnow, index=True)
        alert_type  = Column(String(32), index=True)
        risk_level  = Column(String(16))
        track_ids   = Column(String(64))
        class_names = Column(String(128))
        description = Column(Text)
        location_x  = Column(Float)
        location_y  = Column(Float)
        zone_name   = Column(String(64))
        speed_kmh   = Column(Float, default=0.0)
        tte_seconds = Column(Float, nullable=True)

        def to_dict(self):
            return dict(id=self.id,
                timestamp=self.timestamp.isoformat() if self.timestamp else None,
                alert_type=self.alert_type, risk_level=self.risk_level,
                track_ids=json.loads(self.track_ids or "[]"),
                class_names=json.loads(self.class_names or "[]"),
                description=self.description, location=[self.location_x, self.location_y],
                zone_name=self.zone_name, speed_kmh=self.speed_kmh, tte_seconds=self.tte_seconds)


class EventDatabase:
    def __init__(self, url="sqlite:///data/sentinel_events.db", echo=False):
        if not SA_OK: self._enabled = False; return
        self._enabled = True
        if url.startswith("sqlite:///"):
            Path(url.replace("sqlite:///","")).parent.mkdir(parents=True, exist_ok=True)
        self._engine  = create_engine(url, echo=echo)
        Base.metadata.create_all(self._engine)
        self._Session = sessionmaker(bind=self._engine)
        logger.info(f"DB ready: {url}")

    def save_alert(self, alert) -> Optional[int]:
        if not self._enabled: return None
        try:
            with self._Session() as s:
                rec = AlertRecord(
                    timestamp=datetime.utcnow(), alert_type=alert.alert_type,
                    risk_level=alert.risk_level, track_ids=json.dumps(alert.track_ids),
                    class_names=json.dumps(alert.class_names), description=alert.description,
                    location_x=alert.location_px[0] if alert.location_px else 0,
                    location_y=alert.location_px[1] if alert.location_px else 0,
                    zone_name=alert.zone_name or "", speed_kmh=alert.speed_kmh or 0.0,
                    tte_seconds=alert.time_to_event_sec)
                s.add(rec); s.commit(); return rec.id
        except Exception as e: logger.error(f"DB save: {e}"); return None

    def get_recent(self, limit=200) -> List[dict]:
        if not self._enabled: return []
        try:
            with self._Session() as s:
                rows = s.query(AlertRecord).order_by(desc(AlertRecord.timestamp)).limit(limit).all()
                return [r.to_dict() for r in rows]
        except Exception as e: logger.error(f"DB read: {e}"); return []

    def get_stats(self) -> dict:
        if not self._enabled: return {}
        try:
            with self._Session() as s:
                total = s.query(AlertRecord).count()
                by_type = {}
                for r in s.query(AlertRecord).all():
                    by_type[r.alert_type] = by_type.get(r.alert_type, 0) + 1
                return {"total": total, "by_type": by_type}
        except Exception as e: logger.error(f"DB stats: {e}"); return {}