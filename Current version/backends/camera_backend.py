from .base import CameraBackendBase
import cv2
from cv2.typing import MatLike


class CameraBackend(CameraBackendBase):
    name = 'camera'

    def __init__(self):
        self.cap = None

    def open(self, device: int = 0) -> bool:
        self.close()

        cap = cv2.VideoCapture(device)

        if not cap.isOpened():
            cap.release()
            return False

        self.cap = cap
        return True

    def is_open(self) -> bool:
        return self.cap is not None and self.cap.isOpened()

    def read(self) -> tuple[bool, MatLike | None]:
        if not self.is_open():
            return False, None

        return self.cap.read()

    def close(self) -> None:
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def set_autofocus(self, enabled: bool) -> None:
        if self.is_open():
            self.cap.set(cv2.CAP_PROP_AUTOFOCUS, int(enabled))

    def set_focus(self, value: int) -> None:
        if self.is_open():
            self.cap.set(cv2.CAP_PROP_FOCUS, value)