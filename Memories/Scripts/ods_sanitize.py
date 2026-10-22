from pathlib import Path

from odf.opendocument import load
from odf.table import Table, TableCell, TableRow
from odf.text import P
from odf.teletype import extractText
from openai import OpenAI

# run it :
# `python .\sql\dbsanitize.py`

input_file = Path("./DB_bronze/MK2e_CoreBook.ods")
output_file = Path("./DB_bronze/MK2e_CoreBook_sanitized.ods")
worksheets_to_use = { "Data" }
columns_to_use = { "Data" }


def set_cell_text(cell: TableCell, value: str) -> None:
    for child in list(cell.childNodes):
        cell.removeChild(child)

    cell.addElement(P(text=value))
    TableCell(numbercolumnsrepeated=1)
    cell.setAttribute("numbercolumnsrepeated", "1")


def main() -> None:
    global input_file, output_file
    global worksheets_to_use
    global columns_to_use

    document = load(input_file)

    for worksheet in document.spreadsheet.getElementsByType(Table):
        worksheet_name = worksheet.getAttribute("name")
        rows = worksheet.getElementsByType(TableRow)

        if worksheet_name not in worksheets_to_use:
            continue

        if not rows:
            continue

        header_cells = rows[0].getElementsByType(TableCell)
        headers = {
            extractText(cell).strip(): index
            for index, cell in enumerate(header_cells)
            if extractText(cell).strip()
        }

        required = set(columns_to_use)
        missing = required - headers.keys()

        if missing:
            raise ValueError(
                f"Sheet '{worksheet.getAttribute('name')}' is missing columns: "
                f"{', '.join(missing)}"
            )

        for col_name in columns_to_use:
            working_column = headers[col_name]

            for row_number, row in enumerate(rows[1:], start=2):
                cells = row.getElementsByType(TableCell)

                if len(cells) <= working_column:
                    print(f"Ignored row {row_number}")
                    continue
                
                working_cell = cells[working_column]
                data_type = cells[headers["Type"]]
                data_subtype = cells[headers["SubType"]]
                
                working_text = extractText(working_cell).strip()

                if not working_text:
                    continue

                # Insert new line after ';'
                working_text = working_text.replace(";", ";\n")
                working_text = working_text.replace("\n\n", "\n")
                
                set_cell_text(working_cell, working_text)

    document.save(output_file)
    print(f"Saved translated ODS file to: {output_file}")


if __name__ == "__main__":
    main()