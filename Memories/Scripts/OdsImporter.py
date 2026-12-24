
import json
from pathlib import Path

from odf.opendocument import load
from odf.namespaces import TABLENS
from odf.table import Table, TableCell, TableRow
from odf.text import P
from odf.teletype import extractText
from odf.element import Node

from DataResource import DataResource, DataText

class OdsImporter:
    """Import data from an ODS file and convert to DataResource (for an import in DB)"""
    def __init__(self, input_file: Path):
        self.input_file = input_file
        self.document = load(str(input_file))
        self.resources = []
    
    def reset(self):
        self.resources = []
        
    def load_sheet(self, sheetname: str) -> Table:
        """Load a specific sheet from the ODS document.
        And prepare the headers mapping for column names to indices."""
        
        sheet = self.document.spreadsheet.getElementsByType(Table)
        sheet = next((s for s in sheet if s.getAttribute("name") == sheetname), None)
        if sheet is None:
            raise ValueError(f"Sheet '{sheetname}' not found in the document.")
        self.sheet = sheet
        
        # Get header row and map column names to indices
        rows = sheet.getElementsByType(TableRow)
        headers = {}
        for start, _, cell in self._iter_row_cells(rows[0]):
            header = extractText(cell).strip()
            if header:
                headers.setdefault(header, start)
        self.headers = headers

    @staticmethod
    def _iter_row_cells(row: TableRow):
        column = 0
        cell_types = {
            (TABLENS, "table-cell"),
            (TABLENS, "covered-table-cell"),
        }
        for cell in row.childNodes:
            if getattr(cell, "qname", None) not in cell_types:
                continue
            repeat = int(cell.getAttribute("numbercolumnsrepeated") or 1)
            yield column, column + repeat, cell
            column += repeat
    
    def extract_data_from_row(self, row: TableRow, correspondence: dict) -> dict:
        """Extract data from a single row based on the correspondence mapping."""
        data = {}

        for attribute_name, column_name in correspondence.items():
            if column_name in self.headers:
                cell_index = self.headers[column_name]
                for start, end, cell in self._iter_row_cells(row):
                    if start <= cell_index < end:
                        data[attribute_name] = self.CustomExtractText(cell).strip()
                        break
        return data

    @staticmethod
    def _parse_description(value: str) -> dict[str, str]:
        if not value:
            return {}

        try:
            fields = json.loads(value)
        except json.JSONDecodeError:
            return {"description": value}

        if not isinstance(fields, dict) or not all(
            isinstance(key, str) and isinstance(text, str)
            for key, text in fields.items()
        ):
            raise ValueError("Description JSON must be an object of string fields.")
        return fields
    
    def CustomExtractText(self, odfElement):
        """ Extract text content from an Element, with whitespace represented
            properly. Returns the text, with tabs, spaces, and newlines
            correctly evaluated. This method recursively descends through the
            children of the given element, accumulating text and "unwrapping"
            <text:s>, <text:tab>, and <text:line-break> elements along the way.
            
            PS : The original implementation was the odf lib, but it sucked because
            it didn't manage the 'p' tag for some reason...
        """
        result = [];
        
        
        if len(odfElement.childNodes) != 0:
            for child in odfElement.childNodes:
                if child.nodeType == Node.TEXT_NODE:
                    result.append(child.data)
                elif child.nodeType == Node.ELEMENT_NODE:
                    subElement = child
                    tagName = subElement.qname;
                    if tagName == (u"urn:oasis:names:tc:opendocument:xmlns:text:1.0", u"line-break"):
                        result.append("\n")
                    elif tagName == (u"urn:oasis:names:tc:opendocument:xmlns:text:1.0", u"tab"):
                        result.append("\t")
                    elif tagName == (u"urn:oasis:names:tc:opendocument:xmlns:text:1.0", u"s"):
                        c = subElement.getAttribute('c')
                        if c:
                            spaceCount =  int(c)
                        else:
                            spaceCount = 1

                        result.append(" " * spaceCount)
                    else:
                        if tagName == (u"urn:oasis:names:tc:opendocument:xmlns:text:1.0", u"p"):
                            result.append("\n" + extractText(subElement))
                        else:
                            print(tagName)
                            result.append(extractText(subElement))
        return ''.join(result)

    def import_data_from_sheet(self, sheetname: str, data_correspondence: dict, text_correspondence: dict[dict]) -> list[DataResource]:
        """Import data from a single sheet and convert to DataResource."""
        self.load_sheet(sheetname)
        headers = self.headers
        rows = self.sheet.getElementsByType(TableRow)

        # Retrieve data from each row and create DataResource objects
        for row in rows[1:]:
            row_data = self.extract_data_from_row(row, data_correspondence)
            
            # Create a DataResource object with the extracted data and add it to the resources list
            resource_id = row_data.get("resource_id", 0)
            book_id = row_data.get("book_id", 0)
            tag = row_data.get("tag", "")
            category = row_data.get("category", 0)
            subcategory = row_data.get("subcategory", 0)
            data = row_data.get("data", "")
            
            if not tag:
                print(f"Row {rows.index(row)+1} has no tag. Skipping.")
                continue
            
            resource_data = DataResource(resource_id, book_id, tag, category, subcategory, data)
            self.resources.append(resource_data)
            
            f = open("log.txt", "a", encoding="utf-8")
            for language, text_columns in text_correspondence.items():
                text_data = self.extract_data_from_row(row, text_columns)
                
                # Create a DataText object with the extracted text data
                resource_id = 0
                language_id = language
                name = text_data.get("name", "")
                description = self._parse_description(
                    text_data.get("description", "")
                )
                f.write(json.dumps(description, ensure_ascii=False))
                f.write("\n")

                text_resource = DataText(
                    resource_id, language_id, name, description
                )
                
                # Associate the DataText with the DataResource
                resource_data.text.append(text_resource)
            f.close()

def group_categories(resources: list[DataResource]) -> dict:
    """Group categories and subcategories."""
    categories = {}
    for resource in resources:
        if resource.category not in categories:
            categories[resource.category] = list()
        if resource.subcategory not in categories[resource.category]:
            categories[resource.category].append(resource.subcategory)
    return categories

def format_resource_data(resources: list):
    """Convert Data to curated dictionary, in order to convert it in JSON later.
     And do some formating to avoid annoying characters.
     - Data are separated in ODS file with ';'
     - There may be some japanese specific characters to remove
    """
    
    for resource in resources:
        
        json_data = {}
        for values in resource.data.split(";"):
            t = values.split(":")
            
            if len(t) == 1:
                dt = "Tags"
                v = t[0].strip()
            else:
                dt = t[0].strip()
                v = t[1].strip()

            # Remove various japanese shinaniggans
            v = v.replace("】【", ",")
            v = v.replace("】", "")
            v = v.replace("【", "")
            v = v.replace("・", ",")
            v = v.replace("、", ",")
            
            # Add to the data dictionary
            if dt in json_data.keys():
                print(f"Warning: {resource.tag} already have a '{dt}' data. Will be transformed into a list.")
                if json_data[dt] is not list:
                    json_data[dt] = [ json_data[dt] ]
                json_data[dt].append(v)
            else:
                json_data[dt] = v
                    
        resource.data = json_data
