SORTING_OPTIONS_MTG = [
    ("Color", "color"),
    ("Mana Value", "mana_value"),
    ("Set", "set"),
    ("Price", "price"),
    ("Type", "type"),
    ("Buy Mode", "buy"),
    ("Alpha (A-Z)", "alpha"),
    ("Second Alpha (A-Z)", "second_alpha"),
    ("Rarity", "rarity"),
    ("Finish (Foil)", "finish")
]



class MTGBinSorter:
    """Class for sorting Magic: The Gathering cards into bins based on various criteria."""
    def __init__(self):
        pass
        
    # =====================================================================
    # SORTING & BIN ASSIGNMENT
    # =====================================================================
    @staticmethod
    def is_basic_land(name):
        """Check if card is a basic land"""
        return name.lower() in {"plains", "island", "swamp", "mountain", "forest", "wastes"}

    @staticmethod
    def is_land_card(types):
        """Check if card has 'land' type"""
        if isinstance(types, str):
            return "land" in types.lower()
        elif isinstance(types, list):
            return any("land" in t.lower() for t in types)
        return False

    def get_bin_color(self, card_info):
        """Get bin based on card color"""
        types = card_info.get("type", "") or card_info.get("types", [])
        
        if self.is_land_card(types):
            name = card_info.get("name", "") or card_info.get("card_name", "")
            return "Basic land" if self.is_basic_land(name) else "Nonbasic land"
        
        # Try different color field names
        colors = (card_info.get("colors") or 
                    card_info.get("color") or 
                    card_info.get("Colors") or [])
        
        if isinstance(colors, str):
            colors = [colors]
        
        if not colors or len(colors) == 0:
            return "Colorless"
        
        return "Multicolor" if len(colors) > 1 else colors[0]

    def get_bin_mana(self, card_info):
        """Get bin based on mana value (CMC)"""
        mv = (card_info.get("cmc") or 
                card_info.get("mana_value") or 
                card_info.get("convertedManaCost") or 0)
        
        try:
            return str(mv).capitalize()
        except:
            return "RejectCard"

    def get_bin_set(self, card_info):
        """Get bin based on set code"""
        set_code = (card_info.get("set") or 
                    card_info.get("set_code") or 
                    card_info.get("setCode") or "???").lower()
        
        types = card_info.get("type", "") or card_info.get("types", [])
        
        if isinstance(types, str) and "token" in types.lower():
            return "token"
        elif isinstance(types, list) and any("token" in t.lower() for t in types):
            return "token"
        
        return set_code if set_code != "???" else "RejectCard"

    def get_bin_price(self, card_info, threshold=1000000):
        """Get bin based on price"""
        price_str = (card_info.get("market_price") or 
                    card_info.get("price") or 
                    card_info.get("Price") or "null")
        
        if price_str == "null" or price_str is None:
            return "RejectCard"
        
        try:
            price = float(str(price_str).strip('$'))
        except (ValueError, TypeError):
            return "RejectCard"
        
        # Price binning
        bins = {
            0.02: "tray1",
            0.05: "tray7",
            0.10: "tray14",
            0.25: "tray18",
            0.50: "tray21",
            1.0: "tray24",
            2.0: "tray25",
            4.0: "tray26",
            8.0: "tray27",
            16.0: "tray28",
            32.0: "tray29",
            64.0: "tray30",
            128.0: "tray31",
            float('inf'): "tray32"
        }
        
        for upper_limit, bin_name in bins.items():
            if price <= upper_limit and price <= threshold:
                return bin_name
        
        return "RejectCard"

    def get_bin_type(self, card_info):
        """Get bin based on card type"""
        types = card_info.get("type", "") or card_info.get("types", [])
        
        if isinstance(types, str):
            types = [types]
        
        type_mapping = {
            "creature": "creature",
            "artifact": "artifact",
            "enchantment": "enchantment",
            "instant": "instant",
            "sorcery": "sorcery",
            "battle": "battle",
            "planeswalker": "planeswalker",
            "land": "land",
            "token": "token"
        }
        
        for card_type in types:
            card_type_lower = str(card_type).lower()
            for key, value in type_mapping.items():
                if key in card_type_lower:
                    return value
        
        return "RejectCard"

    def get_bin_alpha(self, card_info):
        """Get bin based on first letter of card name (A-Z alphabetical)"""
        name = (card_info.get("name") or 
                card_info.get("card_name") or 
                card_info.get("Name") or "")
        
        if not name:
            return "RejectCard"
        
        # Get first character and convert to uppercase
        first_char = name.strip()[0].upper()
        
        # Check if it's a letter A-Z
        if first_char.isalpha():
            return first_char
        else:
            # Numbers and symbols go to a special bin
            return "0-9"

    def get_bin_second_alpha(self, card_info):
        """Get bin based on second letter of card name (A-Z alphabetical)

        It is assumed that the cards being sorted have already been sorted
        by first letter.
        """
        name = (card_info.get("name") or 
                card_info.get("card_name") or 
                card_info.get("Name") or "")
        
        if not name:
            return "RejectCard"
        
        # Get second character and convert to uppercase
        second_char = name.strip()[1].upper()
        
        # Check if it's a letter A-Z
        if second_char.isalpha():
            return second_char
        else:
            # Numbers and symbols go to a special bin
            return "0-9"

    def get_bin_rarity(self, card_info):
        """Get bin based on card rarity"""
        rarity = (card_info.get("rarity") or 
                    card_info.get("Rarity") or "").lower()
        
        if not rarity:
            return "RejectCard"
        
        # Standard rarity bins
        rarity_mapping = {
            "common": "Common",
            "uncommon": "Uncommon",
            "rare": "Rare",
            "mythic": "Mythic",
            "mythic rare": "Mythic",
            "special": "Special",
            "bonus": "Bonus",
            "promo": "Promo",
            "token": "Token"
        }
        
        for key, value in rarity_mapping.items():
            if key in rarity:
                return value
        
        return "RejectCard"

    def get_bin_finish(self, card_info):
        """Get bin based on foil/nonfoil finish"""
        # Check various foil field names across different games
        finishes = card_info.get("finishes") or card_info.get("finish") or []
        is_foil = card_info.get("foil") or card_info.get("isFoil") or False
        
        # Handle different data structures
        if isinstance(finishes, list):
            has_foil = any("foil" in str(f).lower() for f in finishes)
            has_nonfoil = any("nonfoil" in str(f).lower() or "normal" in str(f).lower() for f in finishes)
            
            if has_foil and has_nonfoil:
                return "Both"
            elif has_foil:
                return "Foil"
            elif has_nonfoil:
                return "Nonfoil"
        
        # Simple boolean check
        if isinstance(is_foil, bool):
            return "Foil" if is_foil else "Nonfoil"
        
        # String check
        if isinstance(is_foil, str):
            return "Foil" if is_foil.lower() in ["true", "yes", "foil"] else "Nonfoil"
        
        return "Nonfoil"  # Default to nonfoil if unknown

    def get_bin_number(self, card_info, mode, threshold=1000000):
        """
        Get bin number for card based on sorting mode
        Modes: color, mana_value, set, price, type, buy, alpha, rarity, finish
        """
        if not card_info or card_info == "RejectCard":
            return "RejectCard"
        
        if mode == "color":
            return self.get_bin_color(card_info)
        elif mode == "mana_value":
            return self.get_bin_mana(card_info)
        elif mode == "set":
            return self.get_bin_set(card_info)
        elif mode == "price":
            return self.get_bin_price(card_info, 1000000)
        elif mode == "type":
            return self.get_bin_type(card_info)
        elif mode == "buy":
            return self.get_bin_price(card_info, threshold)
        elif mode == "alpha":
            return self.get_bin_alpha(card_info)
        elif mode == "second_alpha":
            return self.get_bin_second_alpha(card_info)
        elif mode == "rarity":
            return self.get_bin_rarity(card_info)
        elif mode == "finish":
            return self.get_bin_finish(card_info)
        else:
            return "RejectCard"
