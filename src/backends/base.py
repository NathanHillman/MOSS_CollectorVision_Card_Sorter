class CameraBackendBase:
    """Base class for camera backend."""

    def open(self, device=0):
        """Open camera device. Return truthy on success."""
        raise NotImplementedError()

    def is_open(self):
        raise NotImplementedError()

    def read(self):
        """Read a frame. Return (ret, frame)."""
        raise NotImplementedError()

    def close(self):
        """Close device and cleanup."""
        raise NotImplementedError()

    def set_autofocus(self, enabled: bool):
        """Turn on/off camera's autofocus feature"""
        raise NotImplementedError()

    def set_focus(self, value):
        """Tell the camera to have a particular focal point."""
        raise NotImplementedError()


class DetectionAndRecognitionBackendBase:
    """Base class for detection and recognition backend."""

    def detect(self, frame):
        """Attempt to detect a card in a single frame. Return detection object or None to fallback."""
        raise NotImplementedError()

    def detection_to_cv2_contour(self, detection, frame_shape):
        """Convert a detection object to a cv2 contour. This is used for drawing the outline on the frame."""
        raise NotImplementedError()

    def get_dewarped_image_from_frame(self, frame, detection):
        """Get the dewarped image from a frame and detection object."""
        raise NotImplementedError()

    def recognize(self, frame_burst):
        """Attempt to recognize a card with a list of image data. Return card_info dict or None to fallback."""
        raise NotImplementedError()

class CollectionBackendBase:
    """Base class for collection backend."""

    def add_card(self, card_info):
        """Add a card to the collection."""
        raise NotImplementedError()

    def remove_card(self, card_id):
        """Remove a card by its ID."""
        raise NotImplementedError()

    def list_cards(self):
        """List all cards in the collection."""
        raise NotImplementedError()
    

class ArduinoBackendBase:
    """Base class for Arduino/serial backend."""

    def connect(self, port, baud):
        """Connect to device. Return True on success."""
        raise NotImplementedError()

    def send(self, cmd):
        """Send a command and return a response (or None)."""
        raise NotImplementedError()

    def wait_for_arduino(self, timeout=10) -> bool:
        """After starting Serial, wait for Arduino boot sequence to finish."""
        raise NotImplementedError()

    def close(self):
        """Close connection."""
        raise NotImplementedError()

    def is_connected(self):
        """Return True if connected."""
        raise NotImplementedError()
