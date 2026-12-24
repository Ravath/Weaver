import json
import os
import shutil
import sqlite3
from pathlib import Path

from import_SW import import_data_from_odsfile as import_SW_data
from import_MK import import_data_from_odsfile as import_MK_data
from import_Tarot import import_data_from_odsfile as import_TR_data

# Parameters
masterDB_path = "./MasterDB/"
db_name = masterDB_path + "master.db"
mgdbbrowser_db = "C:/Users/Ehlion/repos/Tools/mgdatabrowser/DB/master.db"
SW_Sim_db = masterDB_path + "SW_Sim.db"
schema_path = Path(masterDB_path + "schema.sql")
populate_path = Path(masterDB_path + "populate.sql")


def generate_db() -> None:
    """Execute the SQLite schema script to reinitialize the database."""
    schema = Path(schema_path).read_text(encoding="utf-8")
    connection.executescript(schema)
    connection.commit()
    
def populate_db() -> None:
    """Execute a SQLite schema script to populate the database with test data."""
    populate = Path(populate_path).read_text(encoding="utf-8")
    connection.executescript(populate)
    connection.commit()

def print_language_table() -> None:
    cursor.execute("SELECT id, name FROM Languages")
    table = cursor.fetchall()
    for row in table:
        # language   [id]
        #-------------------------------------------------------------------
        # Japanese    [1]
        # English     [2]
        print(f"{row[1]:12}[{row[0]}]")

def print_book_table() -> None:
    cursor.execute("""SELECT b.id, b.name, r.name, r.tag
                   FROM Books b
                   LEFT JOIN Rpgs r ON b.rpg_id = r.id
                   ORDER BY r.tag, b.id""")
    table = cursor.fetchall()
    for row in table:
        # RPG                      [Tag ] - Book                        [id]
        #-------------------------------------------------------------------
        # Meikyuu Kingdom          [MK2e] - Meikyuu Kingdom 2E Corebook [ 1]
        print(f"{row[2]:24} [{row[3]:4}] - {row[1]:20} [{row[0]:2}]")

def print_resources_overall() -> None:
    cursor.execute("""SELECT rs.id, rs.tag, rt.name, l.name, b.tag, rpg.tag
                   FROM Resources rs
                   LEFT JOIN Resource_texts rt ON rs.id = rt.resource_id
                   LEFT JOIN Languages l ON rt.language_id = l.id
                   LEFT JOIN Books b ON rs.book_id = b.id
                   LEFT JOIN Rpgs rpg ON b.rpg_id = rpg.id
                   GROUP BY rpg.tag, b.tag, l.name
                   ORDER BY rpg.tag, b.tag, l.name, rs.tag""")
    table = cursor.fetchall()
    for row in table:
        # RPG  | Book     | Language | Tag and Name of first data
        #-----------------------------------------------
        # MK2e | MK2e_COR | English  | MK2eCC001 | King
        print(f"{row[5] or 'N/A':4} | {row[4] or 'N/A':8} | {row[3] or 'N/A':8} | {row[1] or 'N/A':8} | {row[2] or 'N/A':4}")


def print_categories_table(rpgtag: str, language: str):
    cursor.execute("""SELECT r.tag, l.name, c.category, c.name
                   FROM Categories c
                   LEFT JOIN Rpgs r ON c.rpg_id = r.id
                   LEFT JOIN Languages l ON c.language_id = l.id
                   WHERE c.subcategory = 0 AND r.tag = ? AND l.name = ?
                   ORDER BY r.id, l.id, c.category""",
                   (rpgtag, language,))
    table = cursor.fetchall()
    for row in table:
        # RPG  | Language | [ids] Name
        #-----------------------------------------------
        # MK2e | English  | [0:0] Class               
        # MK2e | English  | [1:0] Skill               
        print(f"{row[0]:<4} | {str(row[1]):<8} | [{row[2]}:0] {row[3]:20}")


def perform_search(rpgtag: str, language: str, categoryid: int):
    """Print the search result of an rpg category.
       Dumps the results with additional data in the dump.txt file.
    """
    dumpfile = open("dump.txt", "w", encoding="utf-8")
    cursor.execute("""SELECT rs.tag, rt.name, rs.data
                   FROM Resources rs
                   LEFT JOIN Resource_texts rt ON rs.id = rt.resource_id
                   LEFT JOIN Languages l ON rt.language_id = l.id
                   LEFT JOIN Books b ON rs.book_id = b.id
                   LEFT JOIN Rpgs rpg ON b.rpg_id = rpg.id
                   WHERE rpg.tag = ? AND l.name = ? AND rs.Category = ? 
                   ORDER BY rpg.tag, b.tag, l.name, rs.tag""",
                   (rpgtag, language, categoryid,))
    table = cursor.fetchall()
    for row in table:
        # Tag       | Name
        #--------------------------
        # T-001     | Poison Needle
        # T-002     | Pit         
        print(f"{row[0] or 'N/A':9} | {row[1] or 'N/A':12}")
        # Tag       | Name          | data (or whatev)
        #---------------------------------------------
        # T-001     | Poison Needle | xxxxxxxxxxxxxxxx
        # T-002     | Pit           | xxxxxxxxxxxxxxxx
        dumpfile.write(f"{row[0] or 'N/A':9} | {row[1] or 'N/A':12} | {row[2]}/n")
    dumpfile.close()

def perform_search_by_tag(rpgtag: str, language: str, tag: str):
    """Print the search result of an rpg category.
       Dumps the results with additional data in the dump.txt file.
    """
    dumpfile = open("dump.txt", "w", encoding="utf-8")
    cursor.execute("""SELECT rs.tag, rt.name, rt.description
                   FROM Resources rs
                   LEFT JOIN Resource_texts rt ON rs.id = rt.resource_id
                   LEFT JOIN Languages l ON rt.language_id = l.id
                   LEFT JOIN Books b ON rs.book_id = b.id
                   LEFT JOIN Rpgs rpg ON b.rpg_id = rpg.id
                   WHERE rpg.tag = ? AND l.name = ? AND rs.tag = ?""",
                   (rpgtag, language, tag,))
    table = cursor.fetchall()
    for row in table:
        # Tag       | Name    
        #--------------------
        # T-001     | Poison 
        # <Description>
        description = row[2] or ""
        try:
            # Make it readable
            description = json.dumps(
                json.loads(description),
                ensure_ascii=False,
                indent=2,
            )
        except json.JSONDecodeError:
            pass
        print(f"{row[0] or 'N/A':9} | {row[1] or 'N/A':12}\n{description}")


if __name__ == "__main__":
    reinitializeDB = True

    # Connection to the RPG Master Database
    connection = sqlite3.connect(db_name)
    cursor = connection.cursor()
    
    # Create the DB
    if reinitializeDB:
        generate_db()
        # populate_db() # This is test data
    else:
        print("Skip DB generation")
    
    if reinitializeDB:
        # Import Sworld World
        sw_input_file = Path("./DB_bronze/SworldWorld/aggregate.ods")
        import_SW_data(sw_input_file, db_name)
        
        # Import Meikyuu Kingdom
        mk_input_file = Path("./DB_bronze/MK2e_CoreBook.ods")
        import_MK_data(mk_input_file, db_name)
        
        if os.path.exists(SW_Sim_db):
            os.remove(SW_Sim_db)
        shutil.copyfile(db_name, SW_Sim_db)
        
        # Import Tarot
        tr_input_file = Path("./DB_bronze/Tarot.ods")
        import_TR_data(tr_input_file, db_name)
        
        if os.path.exists(mgdbbrowser_db):
            os.remove(mgdbbrowser_db)
        shutil.copyfile(db_name, mgdbbrowser_db)

    
    print("Languages________________________")
    print_language_table()
    print()
    
    print("RPG Books________________________")
    print_book_table()
    print()
    
    print("RPG Resources_____________________")
    print_resources_overall()
    print()
    
    print("Categories________________________")
    print_categories_table("MK2e", "English")
    print_categories_table("MK2e", "Japanese")
    print()
    
    print("RPG Search________________________")
    perform_search("MK2e", "English", 0)
    print()
    
    print("Display one________________________")
    perform_search_by_tag("MK2e", "English", "MK2eMo018")
    perform_search_by_tag("SW25", "Japanese", "SW25S0119")
    print()
    

    cursor.close()
    connection.close()