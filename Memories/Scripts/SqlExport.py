import json
import sqlite3

from DataResource import DataResource, DataText

class SqlExport:
    """Export the given DataResource and RPG information to the Sqlite3 Database.
    """
    
    def __init__(self, connection):
        self.connection = connection
        self.cursor = connection.cursor()
    
    def insert_language_if_not_exists(self, language_name: str) -> int:
        """Insert a language into the database if it doesn't already exist.
        Returns the language's ID."""
        
        # Check if already exists
        self.cursor.execute(
            "SELECT id FROM Languages WHERE name = ?",
            (language_name,),
        )
        result = self.cursor.fetchone()
        if result:
            return result[0]  # Return existing language ID
        
        # Insert new language
        self.cursor.execute(
            "INSERT INTO Languages (name) VALUES (?)",
            (language_name,),
        )
        
        self.connection.commit()
        return self.cursor.lastrowid
        
    def insert_rpg_if_not_exists(self, rpg_tag: str, rpg_name: str, major:int, minor:int) -> int:
        """Insert an RPG into the database if it doesn't already exist.
        Returns the RPG's ID."""
        
        # Check if already exists
        self.cursor.execute(
            "SELECT id FROM Rpgs WHERE tag = ?",
            (rpg_tag,),
        )
        result = self.cursor.fetchone()
        if result:
            return result[0]  # Return existing RPG ID
        
        # Insert new RPG
        self.cursor.execute(
            "INSERT INTO Rpgs (tag, name, major, minor) VALUES (?, ?, ?, ?)",
            (rpg_tag, rpg_name, major, minor),
        )
        
        self.connection.commit()
        return self.cursor.lastrowid
    
    def insert_book_if_not_exist(self, rpg_id: int, book_tag: str, book_name: str) -> int:
        """Insert a book into the database if it doesn't already exist.
        Returns the book's ID."""
        
        # Check if already exists
        self.cursor.execute(
            "SELECT id, rpg_id FROM Books WHERE tag = ?",
            (book_tag,),
        )
        result = self.cursor.fetchone()
        if result:
            # The TAG must be unique in the wall database
            if result[1] != rpg_id:
                raise ValueError(f"Book '{book_tag}' already exists but belongs to a different RPG (ID: {result[1]}).")
            return result[0]  # Return existing book ID
        
        # Insert new book
        self.cursor.execute(
            "INSERT INTO Books (rpg_id, tag, name) VALUES (?, ?, ?)",
            (rpg_id, book_tag, book_name),
        )
        
        self.connection.commit()
        return self.cursor.lastrowid
    
    def insert_categories(self, language: str|int, rpg_id: int, categories: dict) -> dict:
        """Insert categories and subcategories into the database.
        Returns a correspondance table : (Category name, Subcategory name) -> 'category id in the DB'"""
        category_ids = {}
        
        # Convert from name to database ID
        if type(language) is str:
            language = self.insert_language_if_not_exists(language)

        # While creating the rows, associate an ID for each category with an incrementing counter.
        category_counter = 0
        for category, subcategories in categories.items():
            subcategory_counter = 0
            
            # Insert the category
            print(language, rpg_id, category_counter, subcategory_counter, category)
            self.cursor.execute(
                """INSERT INTO Categories (language_id, rpg_id, category, subcategory, name) VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(language_id, rpg_id, category, name) DO NOTHING
                    ON CONFLICT(language_id, rpg_id, category, subcategory) DO UPDATE SET name=excluded.name""",
                (language, rpg_id, category_counter, 0, category),
            )
            category_ids[(category,)] = category_counter
            
                # Insert the subcategories of the category
            for subcategory in subcategories:
                subcategory_counter += 1
                print(language, rpg_id, category_counter, subcategory_counter, subcategory)
                self.cursor.execute(
                    """INSERT INTO Categories (language_id, rpg_id, category, subcategory, name) VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(language_id, rpg_id, category, name) DO NOTHING
                    ON CONFLICT(language_id, rpg_id, category, subcategory) DO UPDATE SET name=excluded.name""",
                    (language, rpg_id, category_counter, subcategory_counter, subcategory),
                )
                category_ids[(category, subcategory)] = subcategory_counter
                
            category_counter += 1
            
        self.connection.commit()
        return category_ids
    
    def insert_translated_categories(
        self,
        language: str|int,
        rpg_id: int,
        translations: dict,
        category_ids: dict,
    ) -> dict:
        """Insert category translations while preserving the source category IDs."""
        
        if isinstance(language, str):
            language = self.insert_language_if_not_exists(language)

        for source_key, source_id in category_ids.items():
            if len(source_key) == 1:
                source_name = source_key[0]
                category_id = source_id
                subcategory_id = 0
            elif len(source_key) == 2:
                source_name = source_key[1]
                subcategory_id = source_id
                category_id = category_ids[(source_key[0],)]
            else:
                raise ValueError(f"Invalid category key: {source_key!r}")

            translated_name = translations.get(source_name)
            if translated_name is None:
                print(f"Warning: The category name {translated_name}has no translation. Used as such.")
                translated_name = source_name

            self.cursor.execute(
                """INSERT INTO Categories (language_id, rpg_id, category, subcategory, name)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(language_id, rpg_id, category, subcategory)
                DO UPDATE SET name=excluded.name""",
                (language, rpg_id, category_id, subcategory_id, translated_name),
            )

        self.connection.commit()
        return category_ids

    def insert_resource(self, resource: DataResource, books_correspondence: dict, category_ids: dict):
        """Insert a DataResource into the database."""
        
        # Check if the resource already exists
        self.cursor.execute(
            "SELECT id FROM Resources WHERE tag = ?",
            (resource.tag,),
        )
        result = self.cursor.fetchone()
        
        if result:
            # Update existing
            resource.id = result[0]
            self.cursor.execute(
                "UPDATE Resources SET book_id = ?, category = ?, subcategory = ?, data = ? WHERE id = ?",
                (books_correspondence[resource.book_id]["id"],
                category_ids.get((resource.category,)),
                category_ids.get((resource.category, resource.subcategory)),
                json.dumps(resource.data, ensure_ascii=False),
                resource.id),
            )
        
        else:
            # Create new entry
            self.cursor.execute(
                "INSERT INTO Resources (book_id, tag, category, subcategory, data) VALUES (?, ?, ?, ?, ?)",
                (books_correspondence[resource.book_id]["id"],
                resource.tag,
                category_ids.get((resource.category,)),
                category_ids.get((resource.category, resource.subcategory)),
                json.dumps(resource.data, ensure_ascii=False)),
            )
            resource.resource_id = self.cursor.lastrowid
        
        # Update the associated texts
        for text in resource.text:
            self.insert_text(resource.resource_id, text)
            
        self.connection.commit()

    def insert_text(self, resource_id: int, text: DataText):
        """Insert a DataText into the database."""
        # Ensure we are using DB ids
        text.resource_id = resource_id
        if type(text.language_id) is str:
            text.language_id = self.insert_language_if_not_exists(text.language_id)
        description = json.dumps(text.description, ensure_ascii=False)
        
        # Check if entry already exists
        self.cursor.execute(
            "SELECT resource_id, language_id FROM Resource_texts WHERE resource_id = ? AND language_id = ?",
            (text.resource_id, text.language_id,),
        )
        result = self.cursor.fetchone()
        
        if result:
            # Update existing
            self.cursor.execute(
                "UPDATE Resource_texts SET name = ?, description = ? WHERE resource_id = ? AND language_id = ?",
                (text.name, description, text.resource_id, text.language_id),
            )
        else:
            # Create new entry
            self.cursor.execute(
                "INSERT INTO Resource_texts (resource_id, language_id, name, description) VALUES (?, ?, ?, ?)",
                (text.resource_id, text.language_id, text.name, description),
            )

    def export(self, rpg: dict,
               books_correspondence: dict,
               text_correspondence:dict,
               resources: list[DataResource]):
        
        print("Insert RPG data:")
        rpg_id = self.insert_rpg_if_not_exists(
            rpg["tag"],
            rpg["name"],
            rpg["major"],
            rpg["minor"]
        )
        print(f"""RPG '{rpg["name"]}' in database with ID: {rpg_id}""")

        print("Insert Language data:")
        for language in text_correspondence.keys():
            language_id = self.insert_language_if_not_exists(language)
            print(f"Language '{language}' in database with ID: {language_id}")

        print("Insert Book data:")
        for book_key, book_info in books_correspondence.items():
            book_id = self.insert_book_if_not_exist(
                rpg_id,
                book_info["tag"],
                book_info["name"]
            )
            book_info["id"] = book_id
            print(f"Book '{book_info['name']}' in database with ID: {book_id}")

        category_ids = {}
        print("Insert Category data:")
        for language, values in text_correspondence.items():
            categories = values.get("category_names")
            if categories:
                category_ids = self.insert_categories(language, rpg_id, categories)
                
        print("Insert Translated Category data:")
        for language, values in text_correspondence.items():
            categories = values.get("category_translation")
            if categories:
                category_ids = self.insert_translated_categories(
                    language, rpg_id, categories, category_ids
                )

        print("Insert Ressource data:")
        for resource in resources:
            self.insert_resource(resource, books_correspondence, category_ids)