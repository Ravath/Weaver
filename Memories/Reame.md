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

### Dependances

- Scripts/DataResource.py : The data model used to move the data.
- Scripts/OdsImporter.py : Get the data from a ODS file as DataResource type.
- Scripts/SqlExport.py   : Insert the DataResource to the MasterDB.

## Mise à jour d’une base existante

When updating data, start from the Bronze data, and 
propagate with the Script/DBManagement.py script to generate / update the master DB.

venv activation. Do once :

```powershell
 . .\Scripts\Scripts\Activate.ps1
```

DB Access :

```powershell
python Script/dbmanager.py
```

**Warning:**

Since the scripts currently don't use arguments, manipulation must be done directly in the mains and headers of the files.

