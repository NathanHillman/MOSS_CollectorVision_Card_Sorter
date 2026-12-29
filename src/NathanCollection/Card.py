from ImportsAndGlobalVars import GlobalVars as GV

class Card:
    def __init__(self, cardData, price):
        self.cardData = cardData
        self.price = price

        self.body = ""
        self.ImageSrc = []
        self.rarity = ""
        self.attributes = []
        self.variantSKUs = []
        self.Option1Values = []
        self.handle = ""
        self.title = ""

        self._getAdditionalData()


    @property
    def firstRowData(self):
        return (self.handle, 
                    self.title, 
                    self.body, 
                    GV.csvVendor, 
                    GV.csvProductCategory, 
                    "", 
                    "", 
                    GV.csvPublished, 
                    GV.csvOption1Name, 
                    self.Option1Values[0], 
                    "", 
                    "", 
                    "", 
                    "", 
                    "",
                    "",
                    "",
                    self.variantSKUs[0],
                    GV.csvVariantGrams,
                    GV.csvVariantInventoryTracker,
                    GV.csvVariantInventoryQuantity,
                    GV.csvVariantInventoryPolicy,
                    GV.csvVariantFulfillmentService,
                    self.price,
                    "",
                    GV.csvVariantRequiresShipping,
                    GV.csvVariantTaxable,
                    "",
                    self.ImageSrc[0],
                    1,
                    "",
                    GV.csvGiftCard,
                    "",
                    "",
                    GV.csvGoogleShoppingGoogleProductCategory,
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    self.attributes[0],
                    "",
                    "",
                    "",
                    self.rarity,
                    GV.csvProductType,
                    GV.csvCategory,
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    self.set_identifier,
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    self.themes,
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    GV.csvVariantWeightUnit,
                    "",
                    GV.csvCostPerItem,
                    GV.csvStatus)

    @property
    def seperateFinishRowData(self):
        return (self.handle,
                    "", 
                    "", 
                    "", 
                    "", 
                    "", 
                    "", 
                    "", 
                    "", 
                    self.Option1Values[1], 
                    "", 
                    "", 
                    "", 
                    "", 
                    "",
                    "",
                    "",
                    self.variantSKUs[1],
                    GV.csvVariantGrams,
                    GV.csvVariantInventoryTracker,
                    GV.csvVariantInventoryQuantity,
                    GV.csvVariantInventoryPolicy,
                    GV.csvVariantFulfillmentService,
                    GV.csvVariantPrice,
                    "",
                    GV.csvVariantRequiresShipping,
                    GV.csvVariantTaxable,
                    "",
                    "",
                    "",
                    "",
                    GV.csvGiftCard,
                    "",
                    "",
                    GV.csvGoogleShoppingGoogleProductCategory,
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    self.attributes[1],
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    GV.csvVariantWeightUnit,
                    "",
                    GV.csvCostPerItem,
                    "")
    

    def append(self, sheet):
        # Create the card using the provided data and additional information
        # ... (implementation of card creation logic)
        if len(self.ImageSrc) == 1:
            sheet.append(self.firstRowData)

        elif len(self.ImageSrc) == 2:
            sheet.append(self.firstRowData)

            # Create a new row for the second image
            secondRow = [""] * 64
            secondRow[0] = self.handle
            secondRow[28] = self.ImageSrc[1]
            secondRow[29] = 2
            sheet.append(secondRow)

        # NEW: If there are two seperate finishes for the card, create ONE additional line item to account for this
        if len(self.variantSKUs) == 2:
            sheet.append(self.seperateFinishRowData)

        # Append any additional images to each card    
        for index, image in enumerate(self.extraImages):
            toAppend = [""] * 64
            toAppend[0] = self.handle
            toAppend[28] = image
            toAppend[29] = index + len(self.ImageSrc) + 1
            sheet.append(toAppend)


    def _getAdditionalData(self):
        self._createAttributes()
        self._createVariantSKUs()
        self._createOption1Values()
        self._createHandle()
        self._createTitle()
        self._createRarity()
        self._createBody()
        self._createImageSrc()


    def _createRarity(self):
        return self.cardData["rarity"].capitalize()


    def _createAttributes(self):
        for finish in self.cardData["finishes"]: 
            toAdd = ""

            if self.cardData["border_color"] == "borderless":
                toAdd = "Borderless"

            elif "frame_effects" in self.cardData and "extendedart" in self.cardData["frame_effects"]: 
                toAdd = "Extended Art"

            # To add additional foil types, add them to the GV file in the possibleCardTexturedFoils dictionary
            for FoilTextureKey, FoilTextureValue in GV.possibleCardTexturedFoils.items(): 
                
                if "promo_types" in self.cardData and FoilTextureKey in self.cardData["promo_types"]:
                    toAdd += "\n" + FoilTextureValue

                        
            # If the card didn't have any special foiling...
            if toAdd.find("\n") == -1:

                # To figure out if it is Non-foil or Foil
                if finish == "nonfoil": toAdd += "\nNon-foil"
                
                elif finish == "foil": toAdd += "\nFoil"

                elif finish == "etched": toAdd += "\nEtched"

                else: toAdd = "Error"

            self.attributes.append(toAdd)


    # Pretty easy stuff here, just look at the textures the card comes in and return them as a SKU
    def _createVariantSKUs(self):
        for finish in self.cardData["finishes"]:
            if finish == "foil":
                self.variantSKUs.append(self.cardData["set"].upper() + self.cardData["collector_number"] + "foil")
            else:
                self.variantSKUs.append(self.cardData["set"].upper() + self.cardData["collector_number"])


    # Pretty easy stuff here, just look at the textures the card comes in and return them as a value
    def _createOption1Values(self):
        for finish in self.cardData["finishes"]:
            if finish == "foil":
                self.Option1Values.append("Foil")
            else:
                self.Option1Values.append("Non-Foil")


    def _createHandle(self):
        # The list of pertinent information
        theHandle = []

        """
        Card's name
        """
        # If it is a double sided card, make sure to remove the second side
        cardName = self.cardData.get("flavor_name", self.cardData["name"]).split("//")[0]

        # Define characters to remove
        chars_to_remove = ",!'.:"
        result = ''.join(char for char in cardName if char not in chars_to_remove)

        # Now seperate it by the spaces
        for string in result.split(): theHandle.append(string)

        """
        Card's Texture
        """
        # If the card has both a non-foil and foil texture, only create the handle based on the non-foil
        for string in self.attributes[0].split(): 
            # If the card's finish is non-foil, there is no reason to add it, as this is assumed
            if string != "Non-foil":
                theHandle.append(string)

        """
        This is where mtg always is
        """
        theHandle.append("mtg")

        """
        Card's set
        """
        # Define characters to remove
        chars_to_remove = ",!'.:"
        result = ''.join(char for char in self.cardData["set_name"] if char not in chars_to_remove)
        for string in result.split(): theHandle.append(string)

        """
        Card Number
        """
        theHandle.append(self.cardData["collector_number"])

        self.handle = '-'.join(theHandle).lower()


    def _createTitle(self):
        # The list of pertinent information
        theTitle = []

        """
        Card's name
        """
        # If it is a double sided card, make sure to remove the second side
        cardName = self.cardData.get("flavor_name", self.cardData["name"]).split("//")[0]

        # Now seperate it by the spaces
        for string in cardName.split(): theTitle.append(string)

        """
        Card's Texture
        """
        # If the card has both a non-foil and foil texture, only create the handle based on the non-foil
        for string in self.attributes[0].split():
            # If the card's finish is non-foil, there is no reason to add it, as this is assumed
            if string != "Non-foil":
                theTitle.append(string)

        """
        This is where mtg always is
        """
        theTitle.append("-")
        theTitle.append("MTG")

        """
        Card's set
        """
        for string in self.cardData["set_name"].split(): theTitle.append(string)

        """
        Card Number and Auto-populating near mint condition
        """
        theTitle.append(self.cardData["collector_number"])
        theTitle.append("NM")

        self.title = ' '.join(theTitle)


    def _createBody(self): 
        # If the card only has one side........................
        if "card_faces" not in self.cardData:
            self.body += f"<p class=\"card-text-title\" lang=\"en\"><span class=\"card-text-card-name\">{ self.cardData['name'] }</span>" # The name

            # Mana cost (if applicable)
            if "mana_cost" in self.cardData:
                self.body += f"<span class=\"card-text-mana-cost\"> {self.cardData['mana_cost']}</span></p>\n"

            # Text line and some non-breaking space.
            self.body += f"<p class=\"card-text-type-line\" lang=\"en\">{self.cardData['type_line']}</p>\n\
    <div class=\"card-text-oracle\">\n"

            # Now append on the oracle text. For each line in the text, append it seperately to the return string:
            for line in self.cardData["oracle_text"].split("\n"):
                self.body += f"<p>{line}</p>\n"

            # Done with the Oracle Text
            self.body += "</div>\n"

            # Depending upon whether this is a creature, planeswalker, display P/T or Loyalty 
            if "power" in self.cardData and "toughness" in self.cardData:
                self.body += f"<p class=\"card-text-stats\">{self.cardData['power']}/{self.cardData['toughness']}</p>\n"

            elif "Planeswalker" in self.cardData["type_line"]:
                self.body += f"<p class=\"card-text-stats\">{self.cardData['loyalty']}</p>\n"

        ####################################################################
        # If the card is double-sided, display each side's text and stats
        ####################################################################
        else:
            # A variable for us to know which side of the card the program is on
            front = True

            for cardFace in self.cardData["card_faces"]:
                # The name
                self.body += f"<p class=\"card-text-title\" lang=\"en\"><span class=\"card-text-card-name\">{ cardFace['name'] }</span>"

                if "mana_cost" in cardFace:
                    # Mana cost (if applicable)
                    self.body += f"<span class=\"card-text-mana-cost\"> {cardFace['mana_cost']}</span></p>\n"

                # Text line and some non-breaking space.
                self.body += f"<p class=\"card-text-type-line\" lang=\"en\">{cardFace['type_line']}</p>\n\
    <div class=\"card-text-oracle\">\n"

                # Now append on the oracle text. For each line in the text, append it seperately to the return string:
                for line in cardFace["oracle_text"].split("\n"):
                    self.body += f"<p>{line}</p>\n"
                    
                # End of Oracle text
                self.body += "</div>\n"
                # Depending upon whether this is a creature/vehicle, planeswalker, display P/T or Loyalty 
                if "power" in cardFace and "toughness" in cardFace:
                    self.body += f"<p class=\"card-text-stats\">{cardFace['power']}/{cardFace['toughness']}</p>\n"

                elif "Planeswalker" in cardFace["type_line"]:
                    self.body += f"<p class=\"card-text-stats\">{cardFace['loyalty']}</p>\n"
                    
                elif "Battle" in cardFace["type_line"]:
                    self.body += f"<p class=\"card-text-stats\">{cardFace['defense']}</p>\n"         

                # If we are on the front of the card, add some buffer before outputting the back of it
                if front:
                    self.body += "<p class=\"card-text-box\" lang=\"en\"> </p>\n\
    <p class=\"card-text-box\" lang=\"en\">-------------------------------------------------------</p>\n\
    <p class=\"card-text-box\" lang=\"en\"> </p>\n"
                
                    # Moving to the back!
                    front = False


    def _createImageSrc(self):
        if "image_uris" in self.cardData:
            self.ImageSrc = [self.cardData["image_uris"]["large"]]

        # If the card is double-sided, return a list with both of the images. We'll sort this out later in the AppendToCSV function
        elif "card_faces" in self.cardData:
            self.ImageSrc = [self.cardData["card_faces"][0]["image_uris"]["large"], 
                            self.cardData["card_faces"][1]["image_uris"]["large"]]

        else:
            # If the card has no image, use the missing image
            self.ImageSrc = ["Missing Image"]