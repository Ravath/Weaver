# Import The Meikyuu Kingdom data from a ODS file into the RPG Master Database.

import argparse
from pathlib import Path
import sqlite3

from OdsImporter import OdsImporter, group_categories, format_resource_data
from SqlExport import SqlExport


# Parameters
db_name = Path("./masterDB/master.db")
input_file = Path("./DB_bronze/MK2e_CoreBook.ods")

# Values to insert in the DB for this RPG
rpg = {
    "tag": "MK2e",
    "name": "Meikyuu Kingdom",
    "major": 2,
    "minor": 0,
}

# Correspondance from the Resource_data (SQL column name) to the column header in the ODS File.
data_correspondence = {
    # DB / ods column name
    "book_id": "Book",
    "tag": "Tag",
    "data": "Data",
    "category": "Type",
    "subcategory": "SubType",
}

# Correspondance from the Resouce_text (SQL column name) to the column header in the ODS File for each language.
text_correspondence = {
    "Japanese": {# Language
        # DB / ods column name
        "name": "Name:Jap",
        "description": "Description:Jap",
    },
    "English": {
        "name": "Name:Eng",
        "description": "Description:Eng",
    },
}

# Correspondance from the book name in the ODS file to the identifiers in DB
books_correspondence = {
    "Base": {# in ODS
        # in DB : col/val
        "tag": rpg["tag"] + "_COR",
        "name": "Meikyuu Kingdom 2E Corebook",
    },
}

category_translation = {
    "Class": "クラス",
    "Character": "キャラクター",
    "Skill": "スキル",
    "Job": "ジョブ",
    "AdvancedJob": "上級ジョブ",
    "Item": "アイテム",
    "Weapon": "武具",
    "Rare": "レア－",
    "Search": "探索",
    "Ordinary": "日常",
    "RareWeapon": "レア武具",
    "Recovery": "回復",
    "AdvancedSkill": "上級スキル",
    "Science": "科学",
    "Spectacle": "芸能",
    "Utilitary": "便利",
    "Strike": "肉弾",
    "Firing": "射撃",
    "Tooling": "道具",
    "Astral": "星術",
    "Summoning": "召喚",
    "General": "一般",
    "Negociation": "交渉",
    "Dungeon": "迷宮",
    "Facility": "施設",
    "Residence": "居住",
    "Amusement": "娯楽",
    "Palace": "宮廷",
    "Production": "生産",
    "Faction": "列強",
    "Deposit": "保管",
    "Commons": "公共",
    "Special": "特殊",
    "Trap": "トラップ",
    "Battle": "戦闘",
    "Scenery": "奇観",
    "Ancient": "古典",
    "Hazards": "遭遇",
    "Displace": "移動",
    "Disaster": "災害",
    "MonsterSkill": "モンスタースキル",
    "Weakness:Nemesis": "弱点:Nemesis",
    "Weakness:Kernel": "弱点:Kernel",
    "Weakness:Avatar": "弱点:Avatar",
    "Boss": "支配者",
    "Racial": "属的",
    "Monster": "モンスター",
    "Fairy": "妖精",
    "Oger": "鬼族",
    "Human": "人間",
    "Deep One": "深人",
    "High Rise": "天使",
    "Grotesque": "異形",
    "Fetish": "呪物",
    "Undead": "死霊",
    "Beast": "魔獣",
    "NPC": "NPC",
    "Faction": "列強"
}

def format_resource_tags(rpgtag: str, resources: list):
    """Convert the tags from the ODS file to a DB tag.
    Specific to Meikyuu Kingdom because the Rpg has his own tag system.
    Formula : RpgTag(4letters) + CategoryTag(2letters) + ID(3letters).
     - The ID is the one from the rpg
     - The Category tag is the one from the rpg with some reformating, because it may be one letter, or 2 letters separated by a '-'.
    """
    
    category_tags = set() # List the category tags used for display
    resource_tags = set() # the imported resource tags to check there aren't any duplicate
    tag_convert = { # To convert the category tags manually
        "I" : "It",
        "F" : "Fa",
        "T" : "Tr",
        "M" : "Mo",
        "NPC" : "NP",
    }
    
    for resource in resources:
        tag = resource.tag.strip()
        
        # Transform the MK tag to a valid Rpg DB tag
        rtag = tag[:-3].replace("-", "") # Category tag
        if len(rtag) != 2:
            rtag = tag_convert[rtag]
        rnum = tag[-3:] # id number
        
        # Print the categories associated with each category tag
        if rtag not in category_tags:
            category_tags.add(rtag)
            print("  ", rtag, resource.category, resource.subcategory)
        
        # Update the resource tag
        resource.tag = rpgtag + rtag + rnum
        
        # Check there is no duplicate
        if resource.tag in resource_tags:
            print(f"Error : tag duplicate : {resource.tag}")
        else:
            resource_tags.add(resource.tag)
        # Check the length
        if len(resource.tag) > 9:
            print(f"Error : tag too long : {resource.tag}")
            
    return category_tags


def import_data_from_odsfile(filepath: str|Path, dbpath: str|Path):
    dbconnection = sqlite3.connect(dbpath)
    importer = OdsImporter(filepath)
    
    print("Import data from ODS File:")
    importer.import_data_from_sheet("Data",
                                    data_correspondence,
                                    text_correspondence)

    print(f"  {rpg.values()}")
    print(f"  {text_correspondence.keys()}")
    print(f"  {len(importer.resources)} Items imported successfully")

    print("Sanitize Categories and Subcategories:")
    categories = group_categories(importer.resources)
    text_correspondence["English"]["category_names"] = categories
    text_correspondence["Japanese"]["category_translation"] = category_translation

    # Print for the sake of visual verification
    for category, subcategories in categories.items():
        print(f"  {str(category)}: {', '.join((str(sub) for sub in subcategories))}")

    print("Sanitize Tags:")
    tags = format_resource_tags(rpg["tag"], importer.resources)
    print(f"  {tags}")

    print("Sanitize Data:")
    format_resource_data(importer.resources)

    print("Connect to database")
    db = SqlExport(dbconnection)
    
    db.export(rpg,
              books_correspondence,
              text_correspondence,
              importer.resources)
    print("Done")

if __name__ == "__main__":
    import_data_from_odsfile(input_file, db_name)