from __future__ import annotations
import time
from pathlib import Path
from typing import Generator, Optional, Tuple
import cv2
import numpy as np
from loguru import logger


class CameraSource:
    def __init__(self, source: int | str = 0, width=1280, height=720,
                 fps=30, reconnect_attempts=5):
        self.source = source
        self.target_w = width
        self.target_h = height
        self.target_fps = fps
        self.reconnect_attempts = reconnect_attempts
        self._cap: Optional[cv2.VideoCapture] = None
        self._is_file = isinstance(source, str) and Path(source).exists()
        self._frame_count = 0

    def open(self) -> bool:
        self._cap = cv2.VideoCapture(self.source)
        if not self._cap.isOpened():
            logger.error(f"Cannot open: {self.source}")
            return False
        if not self._is_file:
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH,  self.target_w)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.target_h)
            self._cap.set(cv2.CAP_PROP_FPS,          self.target_fps)
        w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = self._cap.get(cv2.CAP_PROP_FPS)
        logger.info(f"Camera opened | {w}x{h} @ {fps:.0f}fps | {self.source}")
        return True

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        if self._cap is None or not self._cap.isOpened():
            return False, None
        ret, frame = self._cap.read()
        if ret: self._frame_count += 1
        return ret, frame

    def stream(self) -> Generator[np.ndarray, None, None]:
        attempts = 0
        while True:
            if not self.open():
                attempts += 1
                if attempts > self.reconnect_attempts: break
                time.sleep(2); continue
            attempts = 0
            while True:
                ret, frame = self.read()
                if not ret:
                    if self._is_file: self.release(); return
                    self.release(); break
                yield frame

    @property
    def fps(self) -> float:
        if self._cap:
            v = self._cap.get(cv2.CAP_PROP_FPS)
            return v if v > 0 else float(self.target_fps)
        return float(self.target_fps)

    @property
    def width(self) -> int:
        return int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)) if self._cap else self.target_w

    @property
    def height(self) -> int:
        return int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) if self._cap else self.target_h

    def release(self):
        if self._cap: self._cap.release(); self._cap = None

    def __enter__(self): self.open(); return self
    def __exit__(self, *_): self.release()