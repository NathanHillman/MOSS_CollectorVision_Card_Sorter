"""
Nathaniel Hillman
08/11/2026

This class downloads the price data for MTG from TCGCSV,
and converts it into a dictionary with each tcg_id corresponding
to at most 2 different subtypes (Normal and Foil), with each subtype
having full pricing data.

In other words, a 3D dictionary. Quite memory intensive, but we are optimizing for
speed.

tcg_id ---> { "Normal": {
                            "lowPrice": 0.54,
                            ...
                         },
              "Foil: {
                        "lowPrice": 43.21,
                        ...
                     }
            }

*For some reason, tcgplayer also has IDs for each booster box and each kind as well,
    so some of the entries made will never be fetched from the hash map. Just taking
    up space. I don't know how to check that without going super into the weeds, so 
    just deal with it I guess.
"""
import time
import requests
from pathlib import WindowsPath
import pickle

class TCGCSVPriceDictError(Exception):
    pass

# These dicts have tcgplayer_id as the key
class TCGCSVPriceDict:
    def __init__(self, destination_directory: WindowsPath = WindowsPath.cwd()):
        self.CATEGORY_ID = 1
        self.CATEGORY_NAME = "Magic: The Gathering"

        self.BASE_URL = "https://tcgcsv.com"

        # Files created by this script
        self.DATA_DIR = destination_directory
        self.TIMESTAMP_FILE = self.DATA_DIR / "tcgcsv_timestamp.txt"
        self.OUTPUT_DICT_FILE = self.DATA_DIR / "tcgid-price-dict.pkl"

        # TCGCSV asks applications to identify themselves.
        self.USER_AGENT = "MyMagicCardSorter/1.0"

        # TCGCSV recommends at least 100 ms between requests.
        self.REQUEST_DELAY = 0.15

        # Number of attempts for a failed request
        self.MAX_RETRIES = 5

        # Timeout for individual HTTP requests
        self.REQUEST_TIMEOUT = 60

        # Initialize the HTTP session
        self.session = None
        self._initialize_session()

        # Create directory if need be
        self.DATA_DIR.mkdir(exist_ok=True)

        # The loaded dict file
        self.loaded_price_dict = None

    # ============================================================
    # HTTP session
    # ============================================================
    def _initialize_session(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": self.USER_AGENT
        })


    # ============================================================
    # HELPER FUNCTION FOR DOWNLOADING JSON DICT WITH RETRIES
    # ============================================================
    def _get_json(self, url) -> dict:
        """
        Download JSON from TCGCSV with retry handling.
        """
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                response = self.session.get(
                    url,
                    timeout=self.REQUEST_TIMEOUT
                )

                response.raise_for_status()

                data = response.json()

                if not data.get("success", True):
                    raise RuntimeError(
                        f"TCGCSV returned an error for {url}: "
                        f"{data.get('errors')}"
                    )

                return data

            except Exception as e:
                print(
                    f"TCGCSV Request failed "
                    f"(attempt {attempt}/{self.MAX_RETRIES}):"
                )
                print(f"  {url}")
                print(f"  {e}")

                if attempt == self.MAX_RETRIES:
                    raise TCGCSVPriceDictError(f"Max retries exceeded. Failed to download from {url}")

                wait_time = attempt * 2

                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)

    # ============================================================
    # TIMESTAMP RELATED FUNCTIONS
    # ============================================================
    def _get_remote_timestamp(self) -> str:
        """
        Get the current TCGCSV build timestamp.
        """
        url = f"{self.BASE_URL}/last-updated.txt"

        response = self.session.get(
            url,
            timeout=self.REQUEST_TIMEOUT
        )

        response.raise_for_status()

        return response.text.strip()


    def _get_local_timestamp(self) -> str:
        """
        Read the timestamp from our previous successful download.

        Returns None if the timestamp file does not exist.
        """
        if not self.TIMESTAMP_FILE.exists():
            return None

        return self.TIMESTAMP_FILE.read_text(
            encoding="utf-8"
        ).strip()


    def _save_local_timestamp(self, timestamp) -> None:
        """
        Save the TCGCSV timestamp.

        This is deliberately done only after the entire download
        has completed successfully.
        """
        self.TIMESTAMP_FILE.write_text(
            timestamp,
            encoding="utf-8"
        )


    # ============================================================
    # TCGCSV downloading
    # ============================================================
    def _get_magic_groups(self) -> list:
        """
        Get every Magic: The Gathering set/group.
        """
        url = (
            f"{self.BASE_URL}/tcgplayer/"
            f"{self.CATEGORY_ID}/groups"
        )

        data = self._get_json(url)
        groups = data["results"]

        return groups


    def _get_group_prices(self, group_id) -> list:
        """
        Download all prices belonging to one Magic group.
        """
        url = (
            f"{self.BASE_URL}/tcgplayer/"
            f"{self.CATEGORY_ID}/"
            f"{group_id}/prices"
        )

        data = self._get_json(url)

        return data.get("results", [])


    # ============================================================
    # Main download
    # ============================================================
    def _download_magic_prices(self) -> None: 
        """
        Download all Magic prices.
        See orginization at the top of this file.
        """
        groups = self._get_magic_groups()

        # Create a lookup of all cards
        id_to_prices = {}

        # --------------------------------------------------------
        # Download prices
        # --------------------------------------------------------
        for group in groups:
            # Each set (DOM, 10E, etc.) has a specific groupID
            group_id = group["groupId"]

            try:
                # Get the list of prices for a set
                prices = self._get_group_prices(group_id)

                # --------------------------------------------------------
                # If that ID doesn't exist in the dictionary, we'll create 
                #  the entry with the particular finish. 
                # If it already exists, then we are adding an entry to the 
                #  2nd dimension (a new finish)
                # --------------------------------------------------------
                for block in prices:
                    product_id = block.get("productId")
                    finish = block.get("subTypeName")

                    if product_id not in id_to_prices:
                        id_to_prices[product_id] = {}

                    id_to_prices[product_id][finish] = {
                        "lowPrice":
                            block.get(
                                "lowPrice"
                            ),
                        "midPrice":
                            block.get(
                                "midPrice"
                            ),
                        "highPrice":
                            block.get(
                                "highPrice"
                            ),
                        "marketPrice":
                            block.get(
                                "marketPrice"
                            ),
                        "directLowPrice":
                            block.get(
                                "directLowPrice"
                            )
                    }

            except Exception as e:
                raise TCGCSVPriceDictError(f"ERROR downloading prices for "
                                            f"group {group_id}: {e}")

            time.sleep(self.REQUEST_DELAY)


        # --------------------------------------------------------
        # Using pickle, write these all to a file
        # --------------------------------------------------------
        with open(self.OUTPUT_DICT_FILE, 'wb') as pklFile:
                pickle.dump(id_to_prices, pklFile)


    # ============================================================
    # Program entry point for the possible downloading of data
    # ============================================================
    def check_tcgcsv_download(self) -> bool:
        """
        Determines whether an update of the price dictionary is necessary,
        and handles the downloading from tcgcsv.

        Returns True when data is downloaded, returns False if no action taken.
        """
        # Get TCGCSV's current build timestamp
        remote_timestamp = self._get_remote_timestamp()

        # --------------------------------------------------------
        # Compare against our last successful download
        # --------------------------------------------------------
        local_timestamp = self._get_local_timestamp()

        if (
            local_timestamp is not None
            and local_timestamp == remote_timestamp
            and self.OUTPUT_DICT_FILE.exists()
        ):
            print()
            print("TCGCSV has not changed.")
            print(f"{self.OUTPUT_DICT_FILE.name} is already up to date.")

            return False

        # --------------------------------------------------------
        # Something changed (or this is the first run)
        # --------------------------------------------------------
        print()

        if local_timestamp is None:
            print("This is the first download.")

        else:
            print("TCGCSV has been updated.")
            print("Downloading the new Magic data...")


        print()
        try:
            self._download_magic_prices()

        except Exception as e:
            print()
            print("=" * 60)
            print("DOWNLOAD FAILED")
            print("=" * 60)
            print()
            print(e)
            print()
            print("The local timestamp was NOT updated.")
            print("The next run will try again.")

            return False


        # --------------------------------------------------------
        # IMPORTANT:
        #
        # Only update our timestamp after the entire download
        # succeeded.
        # --------------------------------------------------------
        self._save_local_timestamp(remote_timestamp)
        return True

    # ============================================================
    # Functions used to operate on the data
    # ============================================================
    def open_dict(self) -> None:
        """
        Opens the price dictionary for use
        """
        if not self.OUTPUT_DICT_FILE.exists():
            raise TCGCSVPriceDictError("ERROR: " \
                                    "Download file before attempting to use it.")

        # If the bulk dict file exists, load it
        with open(self.OUTPUT_DICT_FILE, 'rb') as pklFile:
            self.loaded_price_dict = pickle.load(pklFile)

    def dict_isOpen(self) -> bool:
        """
        Returns True if the price dictionary is open, False otherwise
        """
        return self.loaded_price_dict is not None

    def get_price_from_id(self, tcg_id: str = None, 
                          isFoil: bool = False, priceType: str = None) -> float:
        """
        Enter the tcgplayer id, whether the card is foil or not, and priceType.
        Returns the price of the card in a float.

        Options for priceType:
            lowPrice
            midPrice
            highPrice
            marketPrice
            directLowPrice
        """
        if not tcg_id or not priceType:
            return None

        finish = "Foil" if isFoil else "Normal"

        # Try to fetch the card info from the dictionary
        try:
            return self.loaded_price_dict[tcg_id][finish][priceType]
        except:
            return None

    def close_dict(self) -> None:
        """
        Close the price dictionary.
        """
        self.loaded_price_dict = None

def main():
    dictionary = TCGCSVPriceDict()

    try:
        if dictionary.check_tcgcsv_download():
            print("Yay!")
    except:
        print("Oops.")

    dictionary.open_dict()

    # Sephiroth, Fabled SOLDIER Surge Foil
    print(dictionary.get_price_from_id(630986, True, "marketPrice"))

if __name__ == "__main__":
    main()

