"""Aggregate configured sheets from an ODS workbook into one ODS table."""

import json
from pathlib import Path

from odf.config import ConfigItem, ConfigItemMapEntry, ConfigItemMapIndexed, ConfigItemMapNamed, ConfigItemSet
from odf.opendocument import load, OpenDocumentSpreadsheet
from odf.style import ParagraphProperties, Style, TableCellProperties, TextProperties
from odf.table import Table, TableCell, TableHeaderRows, TableRow
from odf.text import P
from odf.teletype import extractText


INPUT_FILE = Path("./input.ods")
OUTPUT_FILE = Path("./output.ods")
# Example: {"RPG": "Sword World"} adds a column and value to every row.
LEADING_COLUMNS: dict[str, str] = {  }

# Map each source sheet to output column names and source headers.
# A list of headers for "data" is merged into one JSON text value, for example:
# SHEET_MAPPINGS = {
#     "Weapons": {"name": "Name", "category": "Type", "data": ["Damage", "Range"]},
#     "Spells": {"name": "Spell", "category": "School", "data": ["Level", "Target"]},
# }
SHEET_MAPPINGS: dict[str, dict[str, str | list[str]]] = {}


def add_columns_at_start(
    headers: list[str],
    rows: list[dict[str, str]],
    columns: dict[str, str],
) -> tuple[list[str], list[dict[str, str]]]:
    """Prepend columns, assigning each configured value to every output row."""
    collisions = set(headers).intersection(columns)
    if collisions:
        raise ValueError(f"Leading columns already exist: {', '.join(sorted(collisions))}")

    added_headers = list(columns)
    updated_rows = [
        {**columns, **row}
        for row in rows
    ]
    return [*added_headers, *headers], updated_rows


def generate_tag_values(
    rows: list[dict[str, str]],
    prefix: str,
    type_infixes: dict[str, str],
    type_column: str = "Type",
    counter_digits: int = 3,
) -> list[str]:
    """Build tags with a separate zero-padded counter for each Type."""
    if counter_digits < 1:
        raise ValueError("counter_digits must be at least 1")

    tags = []
    counters: dict[str, int] = {}
    for row in rows:
        resource_type = row.get(type_column, "")
        if resource_type not in type_infixes:
            raise ValueError(
                f"No tag infix configured for {type_column} '{resource_type}'"
            )
        counter = counters.get(resource_type, 0) + 1
        counters[resource_type] = counter
        tags.append(
            f"{prefix}{type_infixes[resource_type]}{counter:0{counter_digits}d}"
        )
    return tags


def freeze_and_format_header(document, sheet: Table, header_row: TableRow) -> None:
    """Style the first row and configure LibreOffice Calc to freeze it."""
    header_style = Style(name="HeaderStyle", family="table-cell")
    header_style.addElement(TableCellProperties(
        backgroundcolor="#345B4A",
        border="0.5pt solid #FFFFFF",
        padding="0.08in",
        verticalalign="middle",
    ))
    header_style.addElement(ParagraphProperties(textalign="center"))
    header_style.addElement(TextProperties(color="#FFFFFF", fontweight="bold"))
    document.automaticstyles.addElement(header_style)

    for cell in header_row.getElementsByType(TableCell):
        cell.setAttribute("stylename", header_style.getAttribute("name"))

    view_settings = ConfigItemSet(name="ooo:view-settings")
    views = ConfigItemMapIndexed(name="Views")
    view = ConfigItemMapEntry()
    view.addElement(ConfigItem(name="ViewId", type="string", text="Default"))
    tables = ConfigItemMapNamed(name="Tables")
    table_view = ConfigItemMapEntry(name=sheet.getAttribute("name"))
    for name, value_type, value in (
        ("CursorPositionX", "int", "0"),
        ("CursorPositionY", "int", "1"),
        ("HorizontalSplitMode", "short", "0"),
        ("HorizontalSplitPosition", "int", "0"),
        ("VerticalSplitMode", "short", "2"),
        ("VerticalSplitPosition", "int", "1"),
        ("ActiveSplitRange", "short", "2"),
        ("PositionLeft", "int", "0"),
        ("PositionRight", "int", "0"),
        ("PositionTop", "int", "1"),
        ("PositionBottom", "int", "0"),
    ):
        table_view.addElement(ConfigItem(name=name, type=value_type, text=value))
    tables.addElement(table_view)
    view.addElement(tables)
    views.addElement(view)
    view_settings.addElement(views)
    document.settings.addElement(view_settings)


def _cell_values(row: TableRow) -> list[str]:
    values = []
    for cell in row.getElementsByType(TableCell):
        value = extractText(cell).strip()
        repeat = int(cell.getAttribute("numbercolumnsrepeated") or 1)
        values.extend([value] * repeat)
    return values


def _sheet_rows(sheet: Table) -> tuple[dict[str, int], list[list[str]]]:
    rows = sheet.getElementsByType(TableRow)
    if not rows:
        return {}, []

    headers = {}
    for index, name in enumerate(_cell_values(rows[0])):
        if name:
            if name in headers:
                raise ValueError(f"Duplicate column header '{name}'")
            headers[name] = index

    return headers, [_cell_values(row) for row in rows[1:]]


def aggregate_workbook(
    input_file: Path,
    output_file: Path,
    sheet_mappings: dict[str, dict[str, str | list[str]]],
    leading_columns: dict[str, str] | None = None,
    tag_prefix: str | None = None,
    tag_infixes: dict[str, str] | None = None,
    tag_counter_digits: int = 3,
) -> None:
    """Write all configured sheet rows to a single output sheet."""
    source_document = load(str(input_file))
    source_sheets = {
        sheet.getAttribute("name"): sheet
        for sheet in source_document.spreadsheet.getElementsByType(Table)
    }

    missing_sheets = set(sheet_mappings) - source_sheets.keys()
    if missing_sheets:
        raise ValueError(f"Configured sheets not found: {', '.join(sorted(missing_sheets))}")
    if not sheet_mappings:
        raise ValueError("SHEET_MAPPINGS must configure at least one source sheet")

    output_headers = list(dict.fromkeys(
        output_column
        for mapping in sheet_mappings.values()
        for output_column in mapping
    ))
    output_rows: list[dict[str, str]] = []

    for sheet_name, mapping in sheet_mappings.items():
        headers, rows = _sheet_rows(source_sheets[sheet_name])
        source_columns = {
            source_name
            for source_names in mapping.values()
            for source_name in (
                source_names if isinstance(source_names, list) else [source_names]
            )
        }
        missing_columns = source_columns - headers.keys()
        if missing_columns:
            raise ValueError(
                f"Sheet '{sheet_name}' is missing columns: "
                f"{', '.join(sorted(missing_columns))}"
            )

        for row in rows:
            output_row: dict[str, str] = {}
            for output_column, source_names in mapping.items():
                if isinstance(source_names, list):
                    values = {
                        source_name: row[headers[source_name]]
                        for source_name in source_names
                        if headers[source_name] < len(row)
                        and row[headers[source_name]]
                    }
                    output_row[output_column] = ";\n".join(f'{k}: {v}' for k,v in values.items()) if values else ""
                    # json.dumps(
                    #     values, ensure_ascii=False, separators=(",", ":")
                    
                else:
                    source_index = headers[source_names]
                    output_row[output_column] = (
                        row[source_index] if source_index < len(row) else ""
                    )

            if any(output_row.values()):
                output_rows.append(output_row)

    if leading_columns:
        output_headers, output_rows = add_columns_at_start(
            output_headers,
            output_rows,
            leading_columns,
        )

    if tag_prefix is not None or tag_infixes is not None:
        if tag_prefix is None or tag_infixes is None:
            raise ValueError("Both tag_prefix and tag_infixes must be provided")
        if "Tag" not in output_headers:
            output_headers.insert(0, "Tag")
        for row, tag in zip(
            output_rows,
            generate_tag_values(
                output_rows,
                tag_prefix,
                tag_infixes,
                counter_digits=tag_counter_digits,
            ),
        ):
            row["Tag"] = tag
    

    result = OpenDocumentSpreadsheet()
    output_sheet = Table(name="Data")
    result.spreadsheet.addElement(output_sheet)

    header_group = TableHeaderRows()
    output_sheet.addElement(header_group)
    header_row = TableRow()
    header_group.addElement(header_row)
    for value in output_headers:
        cell = TableCell(valuetype="string")
        cell.addElement(P(text=value))
        header_row.addElement(cell)
    freeze_and_format_header(result, output_sheet, header_row)

    for row in output_rows:
        table_row = TableRow()
        output_sheet.addElement(table_row)
        for header in output_headers:
            cell = TableCell(valuetype="string")
            cell.addElement(P(text=row.get(header, "")))
            table_row.addElement(cell)

    result.save(str(output_file))


def main() -> None:
    aggregate_workbook(INPUT_FILE, OUTPUT_FILE, SHEET_MAPPINGS, LEADING_COLUMNS)
    print(f"Aggregated ODS saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()