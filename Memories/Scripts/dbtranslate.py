import argparse
import os
from pathlib import Path

from odf.opendocument import load
from odf.table import Table, TableCell, TableRow
from odf.text import P
from odf.teletype import extractText
from openai import OpenAI

OPENAI_API_KEY = "sk-xxx"
# run it :
# `python .\sql\dbtranslate.py .\input.xlsx -o .\translated.xlsx`

input_file = Path("D:/jdr/MeikyuuKingdom/Data_Working.ods")
output_file = Path("D:/jdr/MeikyuuKingdom/Data_output.ods")
column_name_japanese = "Description:Jap"
column_name_english = "Description:Eng"
model="gpt-5.6-luna"
worksheet_to_use = { "Data" }


def translate_text(client: OpenAI, text: str, model: str) -> str:
    response = client.responses.create(
        model=model,
        instructions=(
            "Translate the user's Japanese text into natural English. "
            "Return only the translation, without explanations or quotation marks."
        ),
        input=text,
    )
    return response.output_text.strip()


def set_cell_text(cell: TableCell, value: str) -> None:
    for child in list(cell.childNodes):
        cell.removeChild(child)

    cell.addElement(P(text=value))
    TableCell(numbercolumnsrepeated=1)
    cell.setAttribute("numbercolumnsrepeated", "1")


def main() -> None:
    global input_file, output_file
    global column_name_japanese, column_name_english
    global model
    global worksheet_to_use
    
    parser = argparse.ArgumentParser(
        description="Translate Japanese ODS descriptions into English."
    )
    parser.add_argument(
        "input_file",
        type=Path,
        nargs="?",
        default=input_file,
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=output_file,
        help="Output Excel file. Defaults to <input>_translated.xlsx.",
    )
    parser.add_argument(
        "--model",
        default=model,
        help="OpenAI model to use.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Translate rows even if description_english already has a value.",
    )
    args = parser.parse_args()

    if OPENAI_API_KEY:
        os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("Set the OPENAI_API_KEY environment variable first.")

    document = load(str(args.input_file))
    client = OpenAI()

    for worksheet in document.spreadsheet.getElementsByType(Table):
        worksheet_name = worksheet.getAttribute("name")
        rows = worksheet.getElementsByType(TableRow)

        if not rows:
            continue

        if worksheet_name not in worksheet_to_use:
            continue

        header_cells = rows[0].getElementsByType(TableCell)
        headers = {
            extractText(cell).strip(): index
            for index, cell in enumerate(header_cells)
            if extractText(cell).strip()
        }

        required = {column_name_japanese, column_name_english}
        missing = required - headers.keys()

        if missing:
            raise ValueError(
                f"Sheet '{worksheet.getAttribute('name')}' is missing columns: "
                f"{', '.join(missing)}"
            )

        japanese_column = headers[column_name_japanese]
        english_column = headers[column_name_english]

        for row_number, row in enumerate(rows[1:], start=2):
            cells = row.getElementsByType(TableCell)

            if len(cells) <= max(japanese_column, english_column):
                continue

            japanese_cell = cells[japanese_column]
            english_cell = cells[english_column]

            japanese_text = extractText(japanese_cell).strip()
            existing_translation = extractText(english_cell).strip()

            if not japanese_text:
                continue

            if existing_translation and not args.overwrite:
                continue

            print(
                f"{worksheet.getAttribute('name')}!{row_number}: translating..."
            )

            translation = translate_text(
                client,
                japanese_text,
                args.model,
            )
            set_cell_text(english_cell, translation)

    document.save(str(args.output))
    print(f"Saved translated ODS file to: {args.output}")


if __name__ == "__main__":
    main()