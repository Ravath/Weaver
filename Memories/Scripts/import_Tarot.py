# Import The Meikyuu Kingdom data from a ODS file into the RPG Master Database.

import argparse
from pathlib import Path
import sqlite3

from OdsImporter import OdsImporter, group_categories, format_resource_data
from SqlExport import SqlExport


# Parameters
db_name = Path("./masterDB/master.db")
input_file = Path("./DB_bronze/Tarot.ods")

# Values to insert in the DB for this RPG
rpg_all = {
    "tag": "TR1",
    "name": "Tarot Cards",
    "major": 1,
    "minor": 0,
}
rpg_min = {
    "tag": "TR2",
    "name": "Tarot Cards",
    "major": 2,
    "minor": 0,
}

# Correspondance from the Resource_data (SQL column name) to the column header in the ODS File.
data_correspondence = [
    {
    # DB / ods column name
    "book_id": "Book",
    "tag": "Tag",
    "data": "Data",
    "category": "Category",
    "subcategory": "Subcategory",
    },{
    # DB / ods column name
    "book_id": "Book",
    "tag": "Tag",
    "data": "Data",
    "category": "Category",
    "subcategory": "Subcategory",
}]

# Correspondance from the Resouce_text (SQL column name) to the column header in the ODS File for each language.
text_correspondence_all = {
    "Synthese": {# Language
        # DB / ods column name
        "name": "Name:Synthese",
        "description": "Description:Synthese",
    },
    "Interpretation": {
        "name": "Name:Interpretation",
        "description": "Description:Interpretation",
    },
    "Amour": {
        "name": "Name:Amour",
        "description": "Description:Amour",
    },
    "Travail": {
        "name": "Name:Travail",
        "description": "Description:Travail",
    },
    "Finance": {
        "name": "Name:Finance",
        "description": "Description:Finance",
    },
    "Guidance": {
        "name": "Name:Guidance",
        "description": "Description:Guidance",
    },
}
text_correspondence_min = {
    "Baton": {# Language
        # DB / ods column name
        "name": "Name:Baton",
        "description": "Description:Baton",
    },
    "Coupe": {
        "name": "Name:Coupe",
        "description": "Description:Coupe",
    },
    "Epee": {
        "name": "Name:Epee",
        "description": "Description:Epee",
    },
    "Denier": {
        "name": "Name:Denier",
        "description": "Description:Denier",
    },
}

# Correspondance from the book name in the ODS file to the identifiers in DB
books_correspondence = {
    "Base": {# in ODS
        # in DB : col/val
        "tag": rpg_all["tag"] + "_COR",
        "name": "Interpretations Completes",
    },
    "Mineures": {# in ODS
        # in DB : col/val
        "tag": rpg_min["tag"] + "_MIN",
        "name": "Comparison des Mineures",
    },
}

category_translation = {
    "Generalites": "Generalites",
    "Enseignes": "Enseignes",
    "Mineures": "Mineures",
    "Mineure": "Mineure",
    "Majeure": "Majeure",
    "Honneurs": "Honneurs",
    "Baton": "Baton",
    "Coupe": "Coupe",
    "Epee": "Epee",
    "Denier": "Denier",
    "Atout": "Atout",
}

def import_data_from_odsfile(filepath: str|Path, dbpath: str|Path):
    dbconnection = sqlite3.connect(dbpath)
    importer = OdsImporter(filepath)
    
    print("Import data from ODS File:")
    importer.import_data_from_sheet("All",
                                    data_correspondence[0],
                                    text_correspondence_all)
    res_all = importer.resources
    importer.reset()
    importer.import_data_from_sheet("Mineures",
                                    data_correspondence[1],
                                    text_correspondence_min)
    res_min = importer.resources

    print(f"  {rpg_all.values()}")
    print(f"  {text_correspondence_all.keys()}")
    print(f"  {len(res_all)} Items imported successfully")
    print(f"  {rpg_min.values()}")
    print(f"  {text_correspondence_min.keys()}")
    print(f"  {len(res_min)} Items imported successfully")

    print("Sanitize Categories and Subcategories:")
    categories_all = group_categories(res_all)
    categories_min = group_categories(res_min)
    for v in text_correspondence_all.values():
        v["category_names"] = categories_all
    for v in text_correspondence_min.values():
        v["category_names"] = categories_min

    # Print for the sake of visual verification
    for category, subcategories in categories_all.items():
        print(f"  {str(category)}: {', '.join((str(sub) for sub in subcategories))}")
    for category, subcategories in categories_min.items():
        print(f"  {str(category)}: {', '.join((str(sub) for sub in subcategories))}")

    print("Sanitize Data:")
    format_resource_data(res_all)

    print("Connect to database")
    db = SqlExport(dbconnection)
    
    db.export(rpg_all,
              { "Base": books_correspondence["Base"] },
              text_correspondence_all,
              res_all)
    db.export(rpg_min,
            { "Mineures": books_correspondence["Mineures"] },
            text_correspondence_min,
            res_min)
    print("Done")

if __name__ == "__main__":
    import_data_from_odsfile(input_file, db_name)