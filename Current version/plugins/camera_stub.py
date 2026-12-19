from .base import CameraPluginBase
import cv2
from cv2.typing import MatLike


class Plugin(CameraPluginBase):
    name = 'camera'

    def __init__(self):
        self.cap = None

    def open(self, device: int=0) -> bool:
        self.cap = cv2.VideoCapture(device)
        return bool(self.cap and self.cap.isOpened())

    def is_open(self) -> bool:
        return bool(self.cap.isOpened())

    def read(self) -> tuple[bool, MatLike]:
        if not self.cap:
            return False, None
        return self.cap.read()

    def close(self) -> None:
        if self.cap:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None

    def set_autofocus(self, enabled: bool) -> None:
        if self.cap:
            self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 1 if enabled else 0)

    def set_focus(self, value) -> None:
        if self.cap:
            self.cap.set(cv2.CAP_PROP_FOCUS, value)

