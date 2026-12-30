"""
Nathaniel Hillman
08/11/2026

This class downloads the bulk data files from Scryfall
and then convert it into a dictionary and save it as a pickle file.
It also handles fetching from said dictionary.

Also creates a dictionary mapping scryfallIDs to TCG_ids.
"""
import json
from pathlib import WindowsPath
import pickle
import requests
import gzip

class ScryfallDictsError(Exception):
    pass

# These dicts have scryfall_ids as the key
class ScryfallDicts:
    def __init__(self, destination_directory: WindowsPath = None):
        # The filenames we will be using
        self.DATA_DIR = destination_directory or WindowsPath.cwd()
        self.TEMP_JSON_FILE = self.DATA_DIR / "default-cards.jsonl.gz"

        self.BULK_DICT_FILE = self.DATA_DIR / "default-cards.pkl"
        self.SID_TO_TCGID_FILE = self.DATA_DIR / "scryfall-id_to_tcg-id.pkl"

        self.TIMESTAMP_FILE = self.DATA_DIR / "scryfall_bulk_timestamp.txt"

        # URL to the bulk data page. This page contains the default-cards file
        self.BULK_DATA_URL = "https://api.scryfall.com/bulk-data"
        self.HEADERS = {
            "User-Agent": "MyMagicCardSorter/1.0",
            "Accept": "application/json",
        }

        # The variables that hold the loaded dict file
        self.loaded_bulk_dict = None
        self.loaded_id_to_id_dict = None

        # Create the DATA_DIR
        self.DATA_DIR.mkdir(exist_ok=True)

    # ============================================================================
    # GET CURRENT SCRYFALL BULK VERSION
    # ============================================================================
    def _get_default_cards_info(self) -> None:
        response = requests.get(
            self.BULK_DATA_URL,
            headers=self.HEADERS,
            timeout=30
        )

        response.raise_for_status()
        data = response.json()

        for bulk_file in data["data"]:
            if bulk_file["type"] == "default_cards":
                return (
                    bulk_file["updated_at"],
                    bulk_file["jsonl_download_uri"]
                )

        raise RuntimeError(
            "Could not find Scryfall Default Cards bulk file."
        )

    # ============================================================================
    # TIMESTAMP
    # ============================================================================
    def _get_saved_timestamp(self) -> None:
        if not self.TIMESTAMP_FILE.exists():
            return None

        return self.TIMESTAMP_FILE.read_text().strip()


    def _save_timestamp(self, timestamp) -> None:
        self.TIMESTAMP_FILE.write_text(timestamp)

    # ============================================================================
    # DOWNLOAD DEFAULT CARDS JSONL
    # ============================================================================
    def _download_bulk_data(self, download_uri) -> None:
        response = requests.get(
            download_uri,
            timeout=300
        )

        response.raise_for_status()

        self.TEMP_JSON_FILE.write_bytes(response.content)

    # ============================================================================
    # CREATE DICT FROM THE DEFAULT CARDS JSON AND THE DICT FOR SCRYFALL_ID -> TCG_ID
    # ============================================================================
    def _create_both_dicts_from_bulk_data(self) -> None:
        # Now do the time intesive switch from list to dictionary
        #  with scryfall IDs as keys
        id_to_name = {}

        # Because of possible errors on scryfall, we will rewrite
        #  this dictionary each time instead of just appending new 
        #  cards.
        id_to_id = {}

        with gzip.open(self.TEMP_JSON_FILE, "rt", encoding="utf-8") as file:
            for line in file:
                card = json.loads(line)
                id_to_name[card["id"]] = {k: v for k,v in card.items() if k != "id"}
                try:
                    id_to_id[card["id"]] = card["tcgplayer_id"]
                except:
                    id_to_id[card["id"]] = "DNE"

        with open(self.BULK_DICT_FILE, 'wb') as pklFile:
            pickle.dump(id_to_name, pklFile)

        with open(self.SID_TO_TCGID_FILE, 'wb') as pklFile:
            pickle.dump(id_to_id, pklFile)

    # ============================================================================
    # THE MAIN FUNCTION TO CHECK IF A DOWNLOAD IS NECESSARY,
    #  IF YES DO SO, TURN TO DICTIONARIES, AND RETURN TRUE
    # ============================================================================
    def check_scryfall_download(self) -> bool:
        """
        Determines whether an update of the scryfall default-cards is necessary,
        and handles the downloading from scryfall.

        Returns True when data is downloaded, returns False if no action taken.
        """
        # ---------------------------
        # Check Scryfall bulk version
        # ---------------------------
        current_timestamp, download_uri = (self._get_default_cards_info())
        saved_timestamp = (self._get_saved_timestamp())

        if (
            saved_timestamp is not None
            and current_timestamp == saved_timestamp
        ):
            return False

        # --------------------------
        # Download data and create dict
        # --------------------------
        self._download_bulk_data(download_uri)
        self._create_both_dicts_from_bulk_data()
        self._save_timestamp(current_timestamp)

        return True

    # ============================================================================
    # THE FUNCTIONS TO OPEN THE CARD INFO DICTIONARY AND INTERACT WITH IT
    # ============================================================================
    def open_card_info_dict(self) -> None:
        """
        Open the default cards dictionary
        """
        if not self.BULK_DICT_FILE.exists():
            raise ScryfallDictsError("ERROR: " \
                                    "Download files before attempting to use them.")

        # If the bulk dict file exists, load it
        with open(self.BULK_DICT_FILE, 'rb') as pklFile:
            self.loaded_bulk_dict = pickle.load(pklFile)

    def card_info_dict_isOpen(self) -> bool:
        """
        Returns True if the default cards dictionary is open, False otherwise
        """
        return self.loaded_bulk_dict is not None

    def get_card_from_id(self, scryfall_id: str = None) -> dict:
        """
        Pass in a scryfall id, returns dictionary of card info.

        Example: 
        {   "object": "card",
            "id": "3f4ef7a1-148d-44ac-89ed-0ef379cca0c6",
            "oracle_id": "d2d477a5-f055-4d47-a852-26e8239f2a01",
            "multiverse_ids": [
                27
            ],
            etc.}
        """
        if not scryfall_id:
            return None

        # Try to fetch the card info from the dictionary
        try:
            return self.loaded_bulk_dict[scryfall_id]
        except:
            return None

    def close_card_info_dict(self) -> None:
        """
        Close default cards dictionary.
        """
        self.loaded_bulk_dict = None

    # ============================================================================
    # THE FUNCTIONS TO OPEN THE ID TO ID DICTIONARY AND INTERACT WITH IT
    # ============================================================================
    def open_id_to_id_dict(self) -> None:
        """
        Opens Scryfall ID -> Tcgplayer ID dictionary
        """
        if not self.SID_TO_TCGID_FILE.exists():
            raise ScryfallDictsError("ERROR: " \
                                    "Download files before attempting to use them.")

        # If the bulk dict file exists, load it
        with open(self.SID_TO_TCGID_FILE, 'rb') as pklFile:
            self.loaded_id_to_id_dict = pickle.load(pklFile)

    def id_to_id_dict_isOpen(self) -> bool:
        """
        Return True if Scryfall ID -> Tcgplayer ID dictionary is open, False otherwise
        """
        return self.loaded_id_to_id_dict is not None

    # Returns the tcgplayer_id for a card if it exists in scryfall, 
    #  DNE if not, otherwise None on error
    def get_id_from_id(self, scryfall_id: str = None) -> str:
        """
        Pass in the scryfall ID, and get back either the tcgplayer_id or
        DNE if scryfall has not added it yet for the card.

        Returns None on error.
        """
        if not scryfall_id:
            return None

        # Try to fetch the card info from the dictionary
        try:
            return self.loaded_id_to_id_dict[scryfall_id]
        except:
            return None

    def close_id_to_id_dict(self) -> None:
        """
        Close Scryfall ID -> Tcgplayer ID dictionary
        """
        self.loaded_id_to_id_dict = None

def main():
    scryfall_dicts = ScryfallDicts()
    
    try:
        pass
    except Exception as e:
        print(e)

    if scryfall_dicts.check_scryfall_download():
        print("Yay!")

    scryfall_dicts.open_card_info_dict()
    scryfall_dicts.open_id_to_id_dict()

    # Seymour Guado
    print(scryfall_dicts.get_card_from_id("e141f975-945e-4e2c-ac04-6083b5bdaf16"))
    print(scryfall_dicts.get_id_from_id("e141f975-945e-4e2c-ac04-6083b5bdaf16"))
    # ^ Should be 634962

if __name__ == "__main__":
    main()