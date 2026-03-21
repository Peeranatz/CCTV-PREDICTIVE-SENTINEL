from __future__ import annotations
import json, time
from collections import deque
from typing import Deque, Dict, List
import requests
from loguru import logger
from src.prediction.risk_engine import AlertEvent


class RuleEngine:
    def __init__(self, cooldown_seconds=5., line_token="",
                 mqtt_enabled=False, mqtt_broker="localhost",
                 mqtt_port=1883, mqtt_topic="sentinel/alert", history_size=500):
        self.cooldown=cooldown_seconds; self.line_token=line_token
        self._last: Dict[tuple,float]={}
        self._history: Deque[AlertEvent]=deque(maxlen=history_size)
        self._total=0; self._mqtt=None
        if mqtt_enabled: self._setup_mqtt(mqtt_broker,mqtt_port,mqtt_topic)

    def process(self, alerts: List[AlertEvent]) -> List[AlertEvent]:
        now=time.time(); passed=[]
        for a in alerts:
            key=(a.alert_type,frozenset(a.track_ids))
            if now-self._last.get(key,0)<self.cooldown: continue
            self._last[key]=now; self._history.append(a); self._total+=1
            passed.append(a)
            logger.warning(f"[{a.risk_level}] {a.alert_type} | {a.description}")
            if a.risk_level=="CRITICAL": self._send_line(a)
            self._send_mqtt(a)
        return passed

    @property
    def history(self): return list(self._history)
    @property
    def total(self): return self._total
    def recent(self, n=20): return list(self._history)[-n:]

    def _send_line(self, a):
        if not self.line_token: return
        try:
            requests.post("https://notify-api.line.me/api/notify",
                headers={"Authorization":f"Bearer {self.line_token}"},
                data={"message":f"\n{a.description}"}, timeout=3)
        except Exception as e: logger.debug(f"Line: {e}")

    def _setup_mqtt(self, broker, port, topic):
        try:
            import paho.mqtt.client as mqtt
            self._mqtt=mqtt.Client(); self._mqtt_topic=topic
            self._mqtt.connect(broker,port,60); self._mqtt.loop_start()
            logger.info(f"MQTT: {broker}:{port}")
        except Exception as e: logger.warning(f"MQTT setup: {e}"); self._mqtt=None

    def _send_mqtt(self, a):
        if not self._mqtt: return
        try:
            self._mqtt.publish(self._mqtt_topic, json.dumps(
                dict(type=a.alert_type,level=a.risk_level,
                     description=a.description,track_ids=a.track_ids)))
        except Exception as e: logger.debug(f"MQTT pub: {e}")