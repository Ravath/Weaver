# Import The Meikyuu Kingdom data from a ODS file into the RPG Master Database.

import argparse
from pathlib import Path
import sqlite3

from OdsImporter import OdsImporter, group_categories, format_resource_data
from ods_aggregate import aggregate_workbook
from SqlExport import SqlExport


# General Parameters
db_name = Path("./masterDB/master.db")
input_file = Path("./DB_bronze/SworldWorld/SW_DX.ods")

# Values to insert in the DB for this RPG
rpg = {
    "tag": "SW25",
    "name": "Sword World",
    "major": 2,
    "minor": 5,
}

# Aggregation parameters
AGGREGATE_INPUT_FILE = input_file
AGGREGATE_OUTPUT_FILE = Path("./DB_bronze/SworldWorld/aggregate.ods")
LEADING_COLUMNS: dict[str, str] = {
    "Tag":"",
    "Book": rpg["tag"] + "_DX"
}

SHEET_MAPPINGS = {
    "Armes": {"Type": "種別", "SubType": "カテゴリ", "Name:Jap": "名前",
            "Description:Jap":["概要","備考","効果","形状",],
            "Data": ["ランク",
                "魔法のアイテム",
                "武器タイプ",
                "用法",
                "必筋",
                "命中修正",
                "威力",
                "C値",
                "追加ダメージ",
                "最大装填数",
                "射程",
                "価格",
                "詳細参照頁",
                "知名度",
                "製作時期"
                ]},
    "Armures": {"Type": "種別", "SubType": "カテゴリ", "Name:Jap": "名前",
            "Description:Jap":["概要","備考","効果","形状",],
            "Data": ["魔法のアイテム",
                "ランク",
                "用法",
                "武器タイプ",
                "命中修正",
                "威力",
                "C値",
                "必筋",
                "回避修正",
                "防護点",
                "価格",
                "詳細参照頁",
                "効果",
                "知名度",
                "製作時期"]},
    "Accessoires": {"Type": "種別", "SubType": "区分", "Name:Jap": "名前",
            "Description:Jap":["備考","効果","形状",],
            "Data": ["魔法のアイテム",
                "価格表記",
                "詳細参照頁",
                "効果",
                "知名度",
                "製作時期"]},
    "Equipement": {"Type": "種別", "SubType": "区分", "Name:Jap": "名前",
            "Description:Jap":["備考","効果","形状",],
            "Data": ["魔法のアイテム",
                "用法",
                "威力",
                "C値",
                "追加ダメージ",
                "価格表記",
                "詳細参照頁",
                "効果",
                "知名度",
                "製作時期"]},
    "Techniques": {"Type": "種別", "SubType": "カテゴリー", "Name:Jap": "名前",
            "Description:Jap":["概要", "効果"],
            "Data": ["系統",
                    "可変",
                    "戦闘準備",
                    "置き換え/自動",
                    "自動習得",
                    "前提/条件",
                    "使用",
                    "適用",
                    "リスク"]},	
    "Magie": {"Type": "種別", "SubType": "系統", "Name:Jap": "名前",
            "Description:Jap":["概要", "効果"],
            "Data": ["カテゴリー",
                "レベル",
                "補助動作",
                "戦闘準備",
                "消費",
                "消費調整",
                "対象",
                "射程",
                "形状",
                "時間",
                "抵抗",
                "威力",
                "C値",
                "効果属性"]},
    "Talents": {"Type": "種類", "SubType": "種別", "Name:Jap": "名前",
            "Description:Jap":["概要", "効果"],
            "Data": ["レベル",
                "補助動作",
                "戦闘準備",
                "時間"]},
    "Malediction": {"Type": "種類", "SubType": "種別", "Name:Jap": "名前",
            "Description:Jap":["概要", "効果"],
            "Data": ["レベル",
                "歌唱",
                "ペット",
                "効果条件",
                "基礎楽素",
                "巧奏値",
                "追加楽素",
                "抵抗",
                "属性"]},
    "Melodies": {"Type": "種類", "SubType": "種別", "Name:Jap": "名前",
            "Description:Jap":["概要", "効果"],
            "Data": ["レベル",
                "消費",
                "抵抗",
                "属性"]},
    "Enchantements": {"Type": "種類", "SubType": "種別", "Name:Jap": "名前",
            "Description:Jap":["概要", "効果"],
            "Data": ["レベル",
                "補助動作",
                "戦闘準備",
                "消費",
                "対象",
                "射程",
                "形状",
                "時間",
                "抵抗"]},
    "Equestres": {"Type": "種類", "SubType": "種別", "Name:Jap": "名前",
            "Description:Jap":["概要", "効果"],
            "Data": ["レベル",
                "動作",
                "前提",
                "対応",
                "適用部位"]},
}

TAG_PREFIX = "SW25"
TAG_COUNTER_DIGITS = 4

TAG_INFIXIES = {
    "武器": "W",
    "防具": "A",
    "矢弾": "P",
    "装飾品": "G",
    "装備品": "E",
    "戦闘特技": "C",
    "魔法": "M",
    "必要技能": "S"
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
    # "English": {
    #     "name": "Name:Eng",
    #     "description": "Description:Eng",
    # },
}

# Correspondance from the book name in the ODS file to the identifiers in DB
books_correspondence = {
    "SW25_DX": {# in ODS
        # in DB : col/val
        "tag": rpg["tag"] + "_DX",
        "name": "Sworld World 2.5 DX Corebook",
    },
}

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
    text_correspondence["Japanese"]["category_names"] = categories
    # text_correspondence["English"]["category_names"] = categories

    # Print for the sake of visual verification
    for category, subcategories in categories.items():
        print(f"  {str(category)}: {', '.join((str(sub) for sub in subcategories))}")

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
    
    aggregate_workbook(AGGREGATE_INPUT_FILE,
                       AGGREGATE_OUTPUT_FILE,
                       SHEET_MAPPINGS,
                       LEADING_COLUMNS,
                       TAG_PREFIX,
                       TAG_INFIXIES,
                       TAG_COUNTER_DIGITS)
    
    print(f"Aggregated ODS saved to: {AGGREGATE_OUTPUT_FILE}")
    
    import_data_from_odsfile(AGGREGATE_OUTPUT_FILE, db_name)