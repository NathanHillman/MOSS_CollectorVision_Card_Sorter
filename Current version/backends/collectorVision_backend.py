from .base import DetectionAndRecognitionBackendBase
from pathlib import WindowsPath

from RecognitionClasses.collectorVision_mtg_recognizer import CollectorVisionScanner
from Dictionaries.ScryfallDicts import ScryfallDicts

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

    def recognize(self, frame_burst) -> dict:
        """
        Run Milo, then fetch card info from dictionary

        Returns a dictionary of card info when recognition works, else None
        """
        try:
            id, confidence= self.CVscanner.recognize_card(frame_burst)
            card_info = self.id_to_card_dict.get_card_from_id(id)

            # Add the confidence field to the card, and adjust it to percentage
            card_info["confidence"] = confidence * 100
            return card_info
        except Exception as e:
            print(e)
            return None