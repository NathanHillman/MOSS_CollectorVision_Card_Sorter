# imports
from operator import mod
from pathlib import Path, WindowsPath
import openpyxl
from enum import Enum

class GlobalVars:
    csvColumnHeaders = [ "Handle",
    "Title",
    "Body (HTML)",
    "Vendor",
    "Product Category",
    "Type",
    "Tags",
    "Published",
    "Option1 Name",
    "Option1 Value",
    "Option1 Linked To",
    "Option2 Name",
    "Option2 Value",
    "Option2 Linked To",
    "Option3 Name",
    "Option3 Value",
    "Option3 Linked To",
    "Variant SKU",
    "Variant Grams",
    "Variant Inventory Tracker",
    "Variant Inventory Qty",
    "Variant Inventory Policy",
    "Variant Fullfillment Service",
    "Variant Price",
    "Variant Compare At Price",
    "Variant Requires Shipping",
    "Variant Taxable",
    "Variant Barcode",
    "Image Src",
    "Image Position",
    "Image Alt Text",
    "Gift Card",
    "SEO Title",
    "SEO Description",
    "Google Shopping / Google Product Category",
    "Google Shopping / Gender",
    "Google Shopping / Age Group",
    "Google Shopping / MPN",
    "Google Shopping / Condition",
    "Google Shopping / Custom Product",
    "Google Shopping / Custom Label 0",
    "Google Shopping / Custom Label 1",
    "Google Shopping / Custom Label 2",
    "Google Shopping / Custom Label 3",
    "Google Shopping / Custom Lable 4",
    "Sleeves/Boxes Manufacturer (product.metafields.custom.accessories_manufacturer)",
    "Attributes (product.metafields.custom.attributes)",
    "Base or Expansion (product.metafields.custom.base_or_expansion)",
    "Book type (product.metafields.custom.book_type)",
    "Card Game Accessories (product.metafields.custom.card_game_accessories)",
    "Rarity (product.metafields.custom.card_rarity)",
    "Product Type (product.metafields.custom.card_type)",
    "Category (product.metafields.custom.category)",
    "Dice manufacturer (product.metafields.custom.dice_manufacturer)",
    "Dice per set (product.metafields.custom.dice_per_set)",
    "Game Style (product.metafields.custom.game_style)",
    "Manufacturer (product.metafields.custom.manufacturer)",
    "Maximum Players (product.metafields.custom.maximum_players)",
    "Minimum Players (product.metafields.custom.minimum_players)",
    "Number of Pieces (product.metafields.custom.number_of_pieces)",
    "Playing Time (product.metafields.custom.playing_time)",
    "Publisher (product.metafields.custom.publisher)",
    "RPG Collections (product.metafields.custom.rpg_category)",
    "RPG genres (product.metafields.custom.rpg_genres)",
    "RPG publisher (product.metafields.custom.rpg_publisher)",
    "RPG book types (product.metafields.custom.rpg_types)",
    "Set Name (pproduct.metafields.custom.set_name)",
    "Estimated Ship Date (product.metafields.custom.shipdate)",
    "Sleeve Finish (product.metafields.custom.sleeve_finish)",
    "Google: Custom Product (product.metafields.mm-google-shopping.custom_product)",
    "Board game features (product.metafields.shopify.board-game-features)",
    "Board game mechanics (product.metafields.shopify.board-game-mechanics)",
    "Book cover type (product.metafields.shopify.book-cover-type)",
    "Color (product.metafields.shopify.color-pattern)",
    "Difficulty level (product.metafields.shopify.difficulty-level)",
    "Gameplay skills (product.metafields.shopify.gameplay-skills)",
    "Genre (product.metafields.shopify.genre)",
    "Puzzle theme (product.metafields.shopify.puzzle-theme)",
    "Puzzle type (product.metafields.shopify.puzzle-type)",
    "Recommended age group (product.metafields.shopify.recommended-age-group)",
    "Target audience (product.metafields.shopify.target-audience)",
    "Theme (product.metafields.shopify.theme)",
    "Toy/Game material (product.metafields.shopify.toy-game-material)",
    "Complementary products (product.metafields.shopify--discovery--product_recommendation.complementary_products)",
    "Related products (product.metafields.shopify--discovery--product_recommendation.related_products)",
    "Related products settings (product.metafields.shopify--discovery--product_recommendation.related_products_display)",
    "Search product boosts (product.metafields.shopify--discovery--product_search_boost.queries)",
    "Theme label new (product.metafields.theme.label)",
    "Variant Image",
    "Variant Weight Unit",
    "Variant Tax Code",
    "Cost per item",
    "Status"]

    csvVendor = "Southern Hobby"
    csvProductCategory = "Toys & Games > Games > Card Games"
    csvPublished = "true"
    csvOption1Name = "Card Finish"
    csvVariantGrams = 0
    csvVariantInventoryTracker = "shopify"
    csvVariantInventoryQuantity = 0
    csvVariantInventoryPolicy = "deny"
    csvVariantFulfillmentService = "manual"
    csvVariantRequiresShipping = "true"
    csvVariantTaxable = "true"
    csvGiftCard = "false"
    csvGoogleShoppingGoogleProductCategory = 1247
    csvProductType = "Single"
    csvCategory = "Magic the Gathering"
    csvVariantWeightUnit = "oz"
    csvCostPerItem = 0.00
    csvStatus = "draft"

    possibleRarities = ["special","mythic", "rare", "uncommon", "common"]

    ####################################################################
    #
    # Change this whenever a new foil type comes out.!!!!!!!!!!!!!!!!!!!!!!!!!!
    #  Also, make sure shopify recognizes each of these types
    # 
    ####################################################################
    possibleCardTexturedFoils = {"surgefoil":"Surge Foil",
                                "galaxyfoil":"Galaxy Foil", 
                                "fracturefoil":"Fracture Foil",
                                "manafoil":"Mana Foil",
                                "serialized":"Serialized",
                                "doublerainbow":"Double Rainbow",
                                "boxtopper":"Box Topper",
                                "firstplacefoil":"First Place Foil",
                                "dossier":"Dossier",
                                "confettifoil":"Confetti Foil",
                                "prerelease":"Pre-release",
                                "raisedfoil":"Raised Foil",
                                "silverfoil":"Silver Foil",
                                "judgegift":"Judge Promo"}