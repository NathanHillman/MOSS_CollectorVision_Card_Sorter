from ImportsAndGlobalVars import WindowsPath
from ImportsAndGlobalVars import json
from ImportsAndGlobalVars import GlobalVars as GV
from ImportsAndGlobalVars import re
from Dictionaries.ScryfallDicts import ScryfallDicts
from Dictionaries.TCGCSVPriceDict import TCGCSVPriceDict
import os
import pandas as pd
from Card import Card

class MagicWorkbook:
    def __init__(self, sheet_title: str = "CardData"):
        self.name_of_master_file = "ElderwoodsMagicCards.xlsx"
        self.tcg_dict = TCGCSVPriceDict(WindowsPath("Dictionaries")) #TODO: This may not work

        # Check to see if the xlsx file exists
        if not os.path.exists(self.name_of_master_file):

            # Create a dictionary for the session.
            self.master_dictionary = {}

        else:
            # Otherwise, just open the file and add just the session sheet.
            df = pd.read_excel(self.name_of_master_file)
            self.master_dictionary = df.set_index("id").to_dict(orient="index")

        self.dictionary_of_session = {}

    def addCardToSessionFile(self, card_info: dict) -> None:
        """
        Pass in the current dict, but only the card name and id are stored.
        If there is already a line with the card passed in, then increment the
        quantity variable.

        Returns None.
        """
        scryfall_id = card_info["id"]

        # If the item is in the dict, increment quantity. 
        #  Otherwise, add all necessary card information
        if self.dictionary_of_session[scryfall_id] is not None:
            self.dictionary_of_session[scryfall_id]["Qty"] += 1

        else:
            # If the card has a flavor name, use flavor name (actual name)
            if "flavor_name" in card_info.keys():
                name = card_info["flavor_name"] + " (" + card_info["name"] + ")"
            else:
                name = card_info.get("name", "ERROR! No name for this card!")
            
            self.dictionary_of_session[scryfall_id] = {
                "Name": name,
                "Qty": 1
            }

    def finalizeSessionToMaster(self, scryfall_dict: ScryfallDicts) -> None:
        """
        All items in the Session file are appended to the Master file.

        Pass in a class that handles the scryfall id to card conversion to get
        all necessary data.

        Returns None.
        """
        for 


    # Save the workbook to a file
    def closeWorkbook(self) -> None:
        self.wb.save(WindowsPath(self.name_of_master_file))
        print(f"Workbook saved to {self.name_of_master_file}")
