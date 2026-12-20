from .base import RecognitionPluginBase
from pathlib import WindowsPath

from collectorVision_mtg_recognizer import CollectorVisionScanner
from Dictionaries.ScryfallDicts import ScryfallDicts


class Plugin(RecognitionPluginBase):
    name = 'recognition'

    def __init__(self):
        # Initialize the card fetching
        self.destination_directory = (WindowsPath(__file__).resolve().parents[1] / 'Dictionaries').resolve()
        self.id_to_card_dict = ScryfallDicts(self.destination_directory)
        self.id_to_card_dict.open_card_info_dict()

        # Initialize Milo
        self.CVscanner = CollectorVisionScanner()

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

    def finalize_session_to_master():
        pass