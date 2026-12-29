from .base import DetectionAndRecognitionBackendBase
from pathlib import WindowsPath
import numpy as np
import collector_vision as cvg

from RecognitionClasses.collectorVision_mtg_recognizer import CollectorVisionScanner
from Dictionaries.ScryfallDicts import ScryfallDicts # TODO: Eventually replace this with a tcg_id based dictionary

class CollectorVisionBackend(DetectionAndRecognitionBackendBase):
    """Uses Milo to recognize cards from a burst of frames, then fetches card info from the Scryfall dictionary."""
    def __init__(self, camera_index: int = 0, num_frames: int = 7, min_sharpness: float = 0.0, match_threshold: float = 0.78):
        # Initialize the card fetching
        self.destination_directory = (WindowsPath(__file__).resolve().parents[1] / 'Dictionaries').resolve()
        self.id_to_card_dict = ScryfallDicts(self.destination_directory)
        self.id_to_card_dict.open_card_info_dict()

        # Initialize the variables passed into the constructor
        self.camera_index = camera_index
        self.num_frames = num_frames
        self.min_sharpness = min_sharpness
        self.match_threshold = match_threshold

        # Initialize Milo
        self.CVscanner = CollectorVisionScanner(camera_index, num_frames, min_sharpness, match_threshold)


    def detect(self, frame):
        """Detect a card in a single frame using Cornelius."""
        return self.CVscanner.detect_frame(frame)


    def detection_to_cv2_contour(self, detection: cvg.Detection_Result, frame_shape: tuple[int, int, int]):
        """CollectorVision detection returns normalized (0-1) corner coordinates — scale into
        this frame's pixel space before treating them as a cv2 contour.
        
        Args:
          detection: The detection object returned by CollectorVision.
          frame_shape: The shape of the frame as (height, width, channels).
        
        Returns:
          a cv2 contour as a numpy array of shape (4, 1, 2).
        """
        corners = np.asarray(detection.corners, dtype=np.float32)
        h, w = frame_shape[:2]
        corners = corners * np.array([w, h], dtype=np.float32)
        return corners.astype(np.int32).reshape((-1, 1, 2))


    def get_dewarped_image_from_frame(self, frame, detection=None):
        """Get the dewarped image from a frame and detection object, or None if no usable card was found.

        Args:
          frame: The input frame from the camera.
          detection: Optional pre-computed detection result.

        Returns:
          A PIL Image of the dewarped card, or None if no usable card was found.
        """
        return self.CVscanner.get_dewarped_card(frame, detection)


    ########################################################
    # This one isn't necessary for this class, but it may be useful
    ########################################################
    def get_dewarped_image_array(self, frame, detection=None):
        """Get a BGR array of a dewarped image from a frame, or None if no usable card was found.

        Args:
          frame: The input frame from the camera.
          detection: Optional pre-computed detection result.

        Returns:
          A numpy array of the dewarped image in BGR format, or None if no usable card was found.
        """
        pil_crop = self.CVscanner.get_dewarped_card(frame, detection)

        if pil_crop is None:
            return None
        return np.array(pil_crop)[:, :, ::-1]  # RGB -> BGR
    

    def recognize(self, frame_burst) -> dict:
        """
        Attempts to recognize a card from a list of frames, then fetches card info from dictionary on success.

        Args:
          frame_burst: A list of frames to recognize the card from. The number of frames should match the num_frames parameter used during initialization.

        Returns:
            A dictionary of card info (sourced from Scryfall) when recognition works, else None.
        """
        # Validate the frame burst before attempting recognition
        if len(frame_burst) != self.num_frames:
            raise ValueError(f"Expected {self.num_frames} frames, got {len(frame_burst)}")
        if not frame_burst:
            raise ValueError("Frame burst is empty")
        if not all(pair is not None for pair in frame_burst):
            raise ValueError("Frame burst contains None frames")
        if not all(isinstance(pair, tuple) and \
                    len(pair) == 2 and \
                    isinstance(pair[0], np.ndarray) and \
                    isinstance(pair[1], cvg.DetectionResult) for pair in frame_burst):
            raise ValueError("Frame burst contains non-numpy array frames or non-DetectionResult objects")
        
        if not all(pair[0].shape == frame_burst[0][0].shape for pair in frame_burst):
            raise ValueError("All frames in the burst must have the same shape")
        if not all(pair[0].ndim == 3 for pair in frame_burst):
            raise ValueError("All frames in the burst must be 3-dimensional")
        if not all(pair[0].shape[2] == 3 for pair in frame_burst):
            raise ValueError("All frames in the burst must have 3 channels")
        if not all(pair[0].dtype == np.uint8 for pair in frame_burst):
            raise ValueError("All frames in the burst must have dtype uint8")

        # Attempt to recognize the card from the frame burst
        try:
            id, confidence= self.CVscanner.recognize_card(frame_burst)
            card_info = self.id_to_card_dict.get_card_from_id(id)

            # Add the confidence field to the card, and adjust it to percentage
            card_info["confidence"] = confidence * 100
            return card_info
        except Exception as e:
            print(e)
            return None