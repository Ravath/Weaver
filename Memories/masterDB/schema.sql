PRAGMA encoding = "UTF-8";

-- The languages that are used by the data.
DROP TABLE IF EXISTS Languages;
CREATE TABLE Languages(
    id INTEGER PRIMARY KEY ASC,
    name TEXT UNIQUE NOT NULL
);

-- The RPGs table stores the RPGs that are available in the database.
-- Each RPG has a name and a unique tag that identifies it.
-- The tag is composed of the license tag (RR) and the major and minor version numbers (Ii).
--     Tag Format : RRIi with RR = Licence Tag, I the major version, i the minor version
--     If reach 9, continue with uppercase letters, then lowercase letters.
DROP TABLE IF EXISTS Rpgs;
CREATE TABLE Rpgs(
    id INTEGER PRIMARY KEY ASC,
    tag TEXT(4) UNIQUE NOT NULL,
    name TEXT NOT NULL, -- Only for display. Not null, use the tag for identification instead.
    major INTEGER NOT NULL default(1),
    minor INTEGER NOT NULL default(0)
);

-- The Books table stores the books that are available in the database.
-- Each book has a name and a unique tag that identifies it.
-- The name is not unique, since other rpg's books may have the same name.
--     Use the tag for identification instead.
-- Tag Format : RPG tag + '_' + Book identifier
DROP TABLE IF EXISTS Books;
CREATE TABLE Books(
    id INTEGER PRIMARY KEY ASC,
    rpg_id INTEGER NOT NULL REFERENCES Rpgs(id) ON DELETE CASCADE,
    tag TEXT(8) UNIQUE NOT NULL,
    name TEXT NOT NULL,

    UNIQUE(rpg_id, name)
);

-- The Resources table stores the resources that are available in the database.
-- Each resource has a unique tag that identifies it.
-- Each resource is associated with a book, and the book is associated with an RPG.
-- category and subcategory are used to group resources together,
--     with 0 being the default category and subcategory.
--     If a category doesn't have a subcategory, the subcategory is set to 0.
-- data is a JSON object that contains the resource data.
-- TAG is the - generaly - four letters of the RPG tag, 
--     succeeded by a (1-2) letters for the category if any, and then an identifiying code (numbers and letters).
DROP TABLE IF EXISTS Resources;
CREATE TABLE Resources(
    id INTEGER PRIMARY KEY ASC,
    book_id INTEGER NOT NULL REFERENCES Books(id) ON DELETE CASCADE,
    tag TEXT(9) UNIQUE NOT NULL,
    category INTEGER default(0),
    subcategory INTEGER default(0),
    data TEXT -- JSON
);

-- The Resource_texts table stores the text data for each resource in different languages.
-- Each resource can have multiple text entries, one for each language.
-- The name and description fields are used to store the resource's name and description in the specified language.
-- description is a JSON object that contains the resource text fields.
-- They are a reference from the original book.
DROP TABLE IF EXISTS Resource_texts;
CREATE TABLE Resource_texts(
    id INTEGER PRIMARY KEY ASC,
    resource_id INTEGER NOT NULL REFERENCES Resources(id) ON DELETE CASCADE,
    language_id INTEGER NOT NULL REFERENCES Languages(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT, -- JSON
    Unique(resource_id, language_id)
);

-- The Categories table stores the categories and subcategories for each language.
DROP TABLE IF EXISTS Categories;
CREATE TABLE Categories(
    language_id INTEGER NOT NULL REFERENCES Languages(id) ON DELETE CASCADE,
    rpg_id INTEGER NOT NULL REFERENCES Rpgs(id) ON DELETE CASCADE,
    category INTEGER,
    subcategory INTEGER default(0),
    name TEXT NOT NULL,

    UNIQUE(language_id, rpg_id, category, subcategory),
    UNIQUE(language_id, rpg_id, category, name)
);
