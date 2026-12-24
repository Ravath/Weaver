# Scripts SQL du module Memories

This modules contains the management systems of the different databases

## DB_Bronze

The collection of datas from different RPG books.

## Master DB

The Master Database is a sqlite3 bd file used to aggregate the resource datas from every RPG, in every language.

- master.db : the sqlite3 db file.
- schema.sql : definition of the master db.
- populate.sql : generates some test data fto the master db.

## Scripts

The python scripts used to manage the data.

- Scripts/dbmanager.py : The main scrip to generate and access the db.
- Scripts/dbtranslate.py : Scripts to help translate the data using ChatGPT.
- Scripts/ods_sanitize.py : Used to manipulate data ODS data, especially in order to manage the return chariots.

### RPG specific

- Scripts/import_MK.py : Meikyuu Kingdom RPG 2e
- Scripts/import_SW.py : Sword Kingdom 2.5e
- Scripts/compare_SW_data.py : Compare Sword World Notion CSV exports with SW_DX.ods and save an updated copy. Use `--replace-columns 効果 概要` to replace multiple non-empty CSV properties; `効果` is the default.
- Scripts/import_Tarot.py : Interpretations des cartes du tarot divinatoire

### Dependances

- Scripts/DataResource.py : The data model used to move the data.
- Scripts/OdsImporter.py : Get the data from a ODS file as DataResource type.
- Scripts/SqlExport.py   : Insert the DataResource to the MasterDB.

## Mise à jour d’une base existante

When updating data, start from the Bronze data, and 
propagate with the Script/DBManagement.py script to generate / update the master DB.

venv activation. Do once :

```powershell
 . .\Scripts\venv\Activate.ps1
```

DB Access :

```powershell
python Script/dbmanager.py
```

**Warning:**

Since the scripts currently don't use arguments, manipulation must be done directly in the mains and headers of the files.

## TODO

in import_SW.py
 - When aggregating multiple descriptions with ";"
     > Replace ";" with "\n" instead

-Check convertion de excel > Aggregate > SQL
-Transformer le champ description en json par défaut

In Sword World, 
 - To shiton :
Dans notion : 
      il manque 詳細参照頁, 効果, 知名度, 形状, 製作時期 pour les equipements et accessoires
      il manque 実頁 pour les races
      il manque 正式表記 pour armures et munitions
      - Techniques : nouvelle colonne 自動習得
      - In notion, The items (esp weapons and armors) have a more complete description involving the pages 260+
         need to rename "概要" to "ShortDescription" (in Jp).
         need then separate the "概要" from the "効果" description (create a new "概要" column)
         need to include this in the ods > data to sql
   > Propager ods > sql
 - Dans ods>sql ajouter capa spe raciales -> faire link avec data raciales
 - Dans ods>sql ajouter liste des langues -> faire link avec data raciales
 - Ajouter Dieux et Races à l'import to SQL
 - Demander à Shiton a quoi sert Dieux:Kyougi
