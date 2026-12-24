"""Compare Sword World CSV data with the corresponding sheets in SW_DX.ods."""

import argparse
import csv
from copy import deepcopy
from dataclasses import dataclass
import io
from pathlib import Path
import re
import sys
from typing import Optional
from xml.etree import ElementTree as ET
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
DATA_DIRECTORY = ROOT / "DB_bronze" / "SworldWorld"
CSV_DIRECTORY = DATA_DIRECTORY / "FromNotion"
ODS_FILE = DATA_DIRECTORY / "SW_DX.ods"
LOG_FILE = DATA_DIRECTORY / "compare_log.txt"
OUTPUT_FILE = DATA_DIRECTORY / "SW_DX_updated.ods"
NAME_COLUMN = "名前"
DEFAULT_REPLACE_COLUMNS = ("効果", "概要", "備考", "前提/条件", "系統")

# Equivalent characters to normalize only while matching and comparing values.
VALUE_NORMALIZATIONS = (
    ("～", "~"),
    ("〜", "~"),
    ("、", ";"),
    ("†", "†"),
    ("‡", "‡"),
    ("-", "−"),
    ("+", "＋"),
    ("なし", "-"),
    ("—", "-"),
    
)
VALUE_ALIASES = {
    "Yes": "True",
    "No": "",
    "No": "False",
    "0": ""
}


def _same_columns(*names: str) -> dict[str, str]:
    return {name: name for name in names}


# CSV filename -> ODS sheet -> CSV column name: ODS column name.
# Repeated item names are disambiguated by comparing the other mapped columns.
CSV_TO_ODS = {
    "魔法.csv": {
        "Magie": {
            "columns": {
                **_same_columns(
                    "レベル", "補助動作", "戦闘準備", "名前", "正式表記",
                    "系統", "消費", "消費調整", "対象", "射程", "形状", "時間",
                    "抵抗", "威力", "C値", "効果属性", "出典", "実頁",
                    "マギスフィア", "妖精属性", "神格", "概要", "効果",
                ),
            },
            "long_text_columns": (("概要", "概要"),
                                  ("効果", "効果"),),
        },
    },
    "アイテム.csv": {
        "Armes": {
            "columns": {
                **_same_columns(
                    "名前", "正式表記", "種別", "カテゴリ", "ランク",
                    "魔法のアイテム", "武器タイプ", "用法", "必筋", "命中修正",
                    "威力", "C値", "追加ダメージ", "最大装填数", "射程",
                    "対応するカテゴリ", "価格", "概要", "備考", "詳細参照頁",
                    "出典", "実頁",
                ),
            },
            "long_text_columns": (("概要", "概要"),
                                  ("備考", "備考"),
                                  ("効果", "効果"),
                                  ("知名度", "知名度"),
                                  ("形状", "形状"),
                                  ("製作時期", "製作時期")),
            "filter": {"種別": ("武器", "矢弾")},
        },
        "Armures": {
            "columns": _same_columns(
                "名前", "正式表記", "種別", "カテゴリ", "魔法のアイテム",
                "ランク", "用法", "武器タイプ", "命中修正", "威力", "C値",
                "必筋", "回避修正", "防護点", "価格", "概要", "備考",
                "詳細参照頁", "出典", "実頁",
            ),
            "long_text_columns": (("概要", "概要"),
                                  ("備考", "備考"),
                                  ("効果", "効果"),
                                  ("知名度", "知名度"),
                                  ("形状", "形状"),
                                  ("製作時期", "製作時期")),
            "filter": {"種別": ("防具", "盾")},
        },
        "Accessoires": {
            "columns": _same_columns(
                "名前", "正式表記", "種別", "区分", "魔法のアイテム",
                "価格表記", "価格", "価格下限あり", "名誉点", "備考",
                "出典", "実頁",
            ),
            "long_text_columns": (("備考", "備考"),),
            "filter": {"種別": ("装飾品",)},
        },
        "Equipement": {
            "columns": {
                **_same_columns(
                    "名前", "正式表記", "区分", "魔法のアイテム", "用法",
                    "威力", "C値", "追加ダメージ", "価格表記", "価格", "点数",
                    "価格下限あり", "名誉点", "または武器価格", "備考",
                    "出典", "実頁",
                ),
                "種別": "カテゴリ",
            },
            "long_text_columns": (("備考", "備考"),),
            "filter": {"種別": ("一般装備品", "冒険道具")},
        },
    },
    "戦闘特技.csv": {
        "Techniques": {
            "columns": _same_columns(
                "名前", "カテゴリー", "リスク", "使用", "出典", "前提/条件",
                "効果", "可変", "実頁", "戦闘準備", "概要", "正式表記",
                "系統", "置き換え/自動", "適用",
            ),
            "long_text_columns": (("概要", "概要"), ("効果", "効果")),
        },
    },
    "練技・呪歌・終律・賦術・騎芸.csv": {
        "Talents": {
            "columns": _same_columns(
                "名前", "種別", "レベル", "効果", "実頁", "戦闘準備",
                "時間", "概要", "正式表記", "補助動作",
            ),
            "long_text_columns": (("概要", "概要"), ("効果", "効果")),
            "filter": {"種別": ("練技",)},
        },
        "Malediction": {
            "columns": _same_columns(
                "名前", "種別", "ペット", "レベル", "効果", "効果条件",
                "基礎楽素", "実頁", "巧奏値", "抵抗", "概要", "歌唱",
                "正式表記", "属性", "追加楽素",
            ),
            "long_text_columns": (("概要", "概要"), ("効果", "効果")),
            "filter": {"種別": ("呪歌",)},
        },
        "Melodies": {
            "columns": _same_columns(
                "名前", "種別", "レベル", "効果", "実頁", "属性", "概要",
                "正式表記", "消費", "抵抗",
            ),
            "long_text_columns": (("概要", "概要"), ("効果", "効果")),
            "filter": {"種別": ("終律",)},
        },
        "Enchantements": {
            "columns": _same_columns(
                "名前", "種別", "レベル", "補助動作", "効果", "実頁",
                "戦闘準備", "対象", "射程", "形状", "抵抗", "時間",
                "概要", "正式表記", "消費",
            ),
            "long_text_columns": (("概要", "概要"), ("効果", "効果")),
            "filter": {"種別": ("賦術",)},
        },
        "Equestres": {
            "columns": _same_columns(
                "名前", "種別", "レベル", "効果", "動作", "実頁",
                "前提", "対応", "適用部位", "概要", "正式表記",
            ),
            "long_text_columns": (("概要", "概要"), ("効果", "効果")),
            "filter": {"種別": ("騎芸",)},
        },
    },
    "神格.csv": {
        "Dieux": {
            "columns": _same_columns(
                "名前", "剣", "序列", "教義", "称号", "出典", "実頁",
            ),
            "long_text_columns": (),
        },
    },
    "種族.csv": {
        "Races": {
            "columns": _same_columns(
                "名前", "分類", "初期習得言語", "種族特徴", "選択不可の技能",
            ),
             "出典（書籍" : "出典",
            "long_text_columns": (),
        },
    },
}

SKIPPED_CSV_FILES = {
    # "filename.csv" : "error message : no data in excel, LOL <3"
}

# Sheet -> ODS column -> (CSV value, ODS value) pairs whose differences
# are intentional and should not be reported.
IGNORED_DIFFERENCES = {
    "Armes": {
        "カテゴリ": {
            ("矢弾", "クロスボウ"),
            ("矢弾", "ボウ"),
            ("矢弾", "ガン"),
        },
    },
    "Armures": {
        "種別": {
            ("盾", "防具"),
        },
    },
    "Equipement": {
        "カテゴリ": {
            ("一般装備品", "生活費"),
            ("一般装備品", "薬品"),
            ("冒険道具", "冒険者機能用"),
        },
        "区分": {
            ("冒険用", "技能用"),
            ("一般", "冒険道具"),
        },
    },
    "Magie": {
        "神格": {
            ("始祖神ライフォス", "ライフォス"),
            ("太陽神ティダン", "ティダン"),
            ("妖精神アステリア", "アステリア"),
            ("炎武帝グレンダール", "グレンダール"),
            ("賢神キルヒア", "キルヒア"),
            ("月神シーン", "シーン"),
            ("奈落の盾神イーヴ", "イーヴ"),
            ("導きの星神ハルーラ", "ハルーラ"),
            ("樹神ダリオン", "ダリオン"),
            ("慈愛と復讐の女神ミリッシャ", "ミリッツァ"),
            ("神の指先ミルタバル", "ミルタバル"),
            ("風と雨の女神フルシル", "フルシル"),
            ("鉄道神王ストラスフォード", "ストラスフォード"),
            ("戦神ダルクレム", "ダルクレム"),
            ("海掠神エイリャーク", "エイリャーク"),
            ("父子の女王シャイデス", "ツァイデス"),
            ("狂神ラーリス", "ラーリス"),
        },
    },
    "Talents": {
        "時間": {
            ("10秒(1ラウンド)", "10秒 (1ラウンド)"),
            ("30秒(3ラウンド)", "30秒 (3ラウンド)"),
            ("1分(6ラウンド)", "1分 (6ラウンド)"),
            ("3分(18ラウンド)", "3分 (18ラウンド)"),
        },
    },
}


TABLE_NS = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
TEXT_NS = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
OFFICE_NS = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
CELL_TAGS = {f"{{{TABLE_NS}}}table-cell", f"{{{TABLE_NS}}}covered-table-cell"}
LINK_PREFIX = r"(?:[a-z][a-z0-9+.-]*://|www\.)"
MARKDOWN_LINK_PATTERN = re.compile(
    rf"\[([^\]]+)\]\(\s*{LINK_PREFIX}[^\s)]*\)",
    re.IGNORECASE,
)
LINK_PATTERN = re.compile(
    rf"{LINK_PREFIX}[^\s)]*",
    re.IGNORECASE,
)
PARENTHESIS_PATTERN = re.compile(r"(?P<space>\s*)\((?P<content>[^()]*)\)")


@dataclass
class OdsRecord:
    sheet: str
    row_number: int
    row: ET.Element
    values: dict[str, str]


def _cell_text(cell: Optional[ET.Element]) -> str:
    if cell is None:
        return ""

    paragraphs = cell.findall(f"{{{TEXT_NS}}}p")

    def content(element: ET.Element) -> str:
        parts = [element.text or ""]
        for child in element:
            if child.tag == f"{{{TEXT_NS}}}s":
                spaces = int(child.get(f"{{{TEXT_NS}}}c", "1"))
                parts.append(" " * spaces)
            elif child.tag == f"{{{TEXT_NS}}}tab":
                parts.append("\t")
            elif child.tag == f"{{{TEXT_NS}}}line-break":
                parts.append("\n")
            else:
                parts.append(content(child))
            parts.append(child.tail or "")
        return "".join(parts)

    if paragraphs:
        return "\n".join(content(paragraph) for paragraph in paragraphs).strip()

    for attribute in ("string-value", "value", "boolean-value", "date-value", "time-value"):
        value = cell.get(f"{{{OFFICE_NS}}}{attribute}")
        if value is not None:
            return value.strip()
    return ""


def _cell_at(row: ET.Element, column: int) -> Optional[ET.Element]:
    current_column = 0
    for cell in row:
        if cell.tag not in CELL_TAGS:
            continue
        repeat = int(cell.get(f"{{{TABLE_NS}}}number-columns-repeated", "1"))
        if current_column <= column < current_column + repeat:
            return cell
        current_column += repeat
    return None


def _set_cell_text(row: ET.Element, column: int, value: str) -> None:
    current_column = 0
    children = list(row)
    for child_index, cell in enumerate(children):
        if cell.tag not in CELL_TAGS:
            continue
        repeat_attribute = f"{{{TABLE_NS}}}number-columns-repeated"
        repeat = int(cell.get(repeat_attribute, "1"))
        end_column = current_column + repeat
        if current_column <= column < end_column:
            target = cell
            if repeat > 1:
                before_count = column - current_column
                after_count = end_column - column - 1
                replacements = []
                if before_count:
                    before = deepcopy(cell)
                    before.set(repeat_attribute, str(before_count))
                    replacements.append(before)
                target = deepcopy(cell)
                target.attrib.pop(repeat_attribute, None)
                replacements.append(target)
                if after_count:
                    after = deepcopy(cell)
                    after.set(repeat_attribute, str(after_count))
                    replacements.append(after)
                row.remove(cell)
                for offset, replacement in enumerate(replacements):
                    row.insert(child_index + offset, replacement)
            for existing_child in list(target):
                target.remove(existing_child)
            for attribute in (
                "formula", "value", "string-value", "boolean-value",
                "date-value", "time-value",
            ):
                target.attrib.pop(f"{{{OFFICE_NS}}}{attribute}", None)
            target.set(f"{{{OFFICE_NS}}}value-type", "string")
            paragraph = ET.SubElement(target, f"{{{TEXT_NS}}}p")
            segments = value.replace("\r\n", "\n").replace("\r", "\n").split("\n")
            paragraph.text = segments[0]
            for segment in segments[1:]:
                line_break = ET.SubElement(paragraph, f"{{{TEXT_NS}}}line-break")
                line_break.tail = segment
            return
        current_column = end_column

    missing_count = column - current_column
    if missing_count > 0:
        blank = ET.SubElement(row, f"{{{TABLE_NS}}}table-cell")
        if missing_count > 1:
            blank.set(f"{{{TABLE_NS}}}number-columns-repeated", str(missing_count))
    target = ET.SubElement(row, f"{{{TABLE_NS}}}table-cell")
    target.set(f"{{{OFFICE_NS}}}value-type", "string")
    paragraph = ET.SubElement(target, f"{{{TEXT_NS}}}p")
    segments = value.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    paragraph.text = segments[0]
    for segment in segments[1:]:
        line_break = ET.SubElement(paragraph, f"{{{TEXT_NS}}}line-break")
        line_break.tail = segment


def _register_namespaces(xml_data: bytes) -> None:
    for _, (prefix, uri) in ET.iterparse(io.BytesIO(xml_data), events=("start-ns",)):
        if prefix.startswith("ns") and prefix[2:].isdigit():
            continue
        ET.register_namespace(prefix or "", uri)


def _load_sheets(
    xml_data: bytes,
) -> tuple[ET.Element, dict[str, list[OdsRecord]], dict[str, dict[str, int]]]:
    _register_namespaces(xml_data)
    root = ET.fromstring(xml_data)
    wanted_sheets = {
        sheet
        for file_mapping in CSV_TO_ODS.values()
        for sheet in file_mapping
    }
    sheets: dict[str, list[OdsRecord]] = {}
    headers_by_sheet: dict[str, dict[str, int]] = {}

    for sheet_element in root.iter(f"{{{TABLE_NS}}}table"):
        sheet_name = sheet_element.get(f"{{{TABLE_NS}}}name", "")
        if sheet_name not in wanted_sheets:
            continue
        rows = list(sheet_element.iter(f"{{{TABLE_NS}}}table-row"))
        if not rows:
            raise ValueError(f"ODS sheet '{sheet_name}' has no header row.")

        headers: dict[str, int] = {}
        column = 0
        for cell in rows[0]:
            if cell.tag not in CELL_TAGS:
                continue
            header = _cell_text(cell)
            repeat = int(cell.get(f"{{{TABLE_NS}}}number-columns-repeated", "1"))
            if header:
                if repeat != 1:
                    raise ValueError(
                        f"ODS sheet '{sheet_name}' repeats header '{header}'."
                    )
                if header in headers:
                    raise ValueError(
                        f"ODS sheet '{sheet_name}' has duplicate header '{header}'."
                    )
                headers[header] = column
            column += repeat

        records: list[OdsRecord] = []
        logical_row_number = 2
        for row in rows[1:]:
            repeated_rows = int(row.get(f"{{{TABLE_NS}}}number-rows-repeated", "1"))
            name_column = headers.get(NAME_COLUMN)
            name = _cell_text(_cell_at(row, name_column)) if name_column is not None else ""
            if name:
                values = {
                    header: _cell_text(_cell_at(row, index))
                    for header, index in headers.items()
                }
                for repeat_index in range(repeated_rows):
                    records.append(
                        OdsRecord(
                            sheet=sheet_name,
                            row_number=logical_row_number + repeat_index,
                            row=row,
                            values=values,
                        )
                    )
            logical_row_number += repeated_rows

        sheets[sheet_name] = records
        headers_by_sheet[sheet_name] = headers

    missing_sheets = wanted_sheets - sheets.keys()
    if missing_sheets:
        raise ValueError(f"ODS sheets not found: {', '.join(sorted(missing_sheets))}")
    return root, sheets, headers_by_sheet


def _read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError(f"CSV file has no header row: {path}")
        rows = [
            {key: (value or "").strip() for key, value in row.items() if key is not None}
            for row in reader
        ]
        return rows, reader.fieldnames


def _normalize_value(value: str) -> str:
    for source, replacement in VALUE_NORMALIZATIONS:
        value = value.replace(source, replacement)
    value = MARKDOWN_LINK_PATTERN.sub(r"\1", value)
    def remove_parenthesized_link(match: re.Match[str]) -> str:
        content = match.group("content")
        if not LINK_PATTERN.search(content):
            return match.group()
        content = LINK_PATTERN.sub("", content).strip()
        if content:
            return f"{match.group('space')}({content})"
        return ""

    value = PARENTHESIS_PATTERN.sub(remove_parenthesized_link, value)
    return VALUE_ALIASES.get(value, value)


def _values_match(
    sheet: str,
    ods_column: str,
    csv_value: str,
    ods_value: str,
) -> bool:
    if _normalize_value(csv_value) == _normalize_value(ods_value):
        return True
    ignored_values = IGNORED_DIFFERENCES.get(sheet, {}).get(ods_column, set())
    return (csv_value, ods_value) in ignored_values


def _score_match(csv_row: dict[str, str], record: OdsRecord, columns: dict[str, str]) -> int:
    return sum(
        _values_match(
            record.sheet,
            ods_column,
            csv_row.get(csv_column, ""),
            record.values.get(ods_column, ""),
        )
        for csv_column, ods_column in columns.items()
        if csv_column != NAME_COLUMN
    )


def _matches_row_filter(csv_row: dict[str, str], mapping: dict) -> bool:
    return all(
        csv_row.get(column, "") in allowed_values
        for column, allowed_values in mapping.get("filter", {}).items()
    )


def _compare(
    csv_directory: Path,
    ods_file: Path,
    output_file: Path,
    replace_columns: tuple[str, ...],
) -> None:
    with ZipFile(ods_file, "r") as source_archive:
        xml_data = source_archive.read("content.xml")
        root, ods_sheets, headers_by_sheet = _load_sheets(xml_data)

    difference_count = 0
    filled_long_text_fields = 0
    replaced_fields = 0
    unmatched_count = 0
    for csv_filename, reason in SKIPPED_CSV_FILES.items():
        print(f"Skipping {csv_filename}: {reason}.")

    for csv_filename, sheet_mappings in CSV_TO_ODS.items():
        csv_path = csv_directory / csv_filename
        csv_rows, csv_headers = _read_csv(csv_path)
        sheet_names = tuple(sheet_mappings)

        for sheet_name, mapping in sheet_mappings.items():
            missing_csv_columns = set(mapping["columns"]) - set(csv_headers)
            missing_ods_columns = set(mapping["columns"].values()) - set(
                headers_by_sheet[sheet_name]
            )
            long_text_columns = mapping["long_text_columns"]
            row_filter = mapping.get("filter", {})
            missing_csv_columns.update(set(row_filter) - set(csv_headers))
            for csv_column, ods_column in long_text_columns:
                if csv_column not in csv_headers:
                    missing_csv_columns.add(csv_column)
                if ods_column not in headers_by_sheet[sheet_name]:
                    missing_ods_columns.add(ods_column)
            if missing_csv_columns:
                raise ValueError(
                    f"{csv_filename} is missing CSV columns: "
                    f"{', '.join(sorted(missing_csv_columns))}"
                )
            if missing_ods_columns:
                raise ValueError(
                    f"ODS sheet '{sheet_name}' is missing columns: "
                    f"{', '.join(sorted(missing_ods_columns))}"
                )

        available_records = [
            record
            for sheet_name in sheet_names
            for record in ods_sheets[sheet_name]
        ]
        used_records: set[int] = set()

        for csv_row_number, csv_row in enumerate(csv_rows, start=2):
            name = csv_row.get(NAME_COLUMN, "")
            if not name:
                print(
                    f"WARNING: {csv_filename} row {csv_row_number} has an "
                    f"empty '{NAME_COLUMN}'."
                )
                unmatched_count += 1
                continue

            candidates = [
                (record, sheet_mappings[record.sheet])
                for record in available_records
                if _matches_row_filter(
                    csv_row, sheet_mappings[record.sheet]
                )
                and _normalize_value(record.values.get(NAME_COLUMN, ""))
                == _normalize_value(name)
                and id(record) not in used_records
            ]
            if not candidates:
                print(f"WARNING: no ODS match for '{name}' from {csv_filename}.")
                unmatched_count += 1
                continue

            record, mapping = max(
                candidates,
                key=lambda candidate: _score_match(
                    csv_row, candidate[0], candidate[1]["columns"]
                ),
            )
            used_records.add(id(record))

            long_text_columns = mapping["long_text_columns"]
            long_text_pairs = set(long_text_columns)
            differences = []
            for csv_column, ods_column in mapping["columns"].items():
                if csv_column == NAME_COLUMN or (csv_column, ods_column) in long_text_pairs:
                    continue
                csv_value = csv_row.get(csv_column, "")
                ods_value = record.values.get(ods_column, "")
                if not _values_match(
                    record.sheet, ods_column, csv_value, ods_value
                ):
                    differences.append((csv_column, ods_column, csv_value, ods_value))

            long_text_values = []
            for csv_column, ods_column in long_text_columns:
                csv_value = csv_row.get(csv_column, "")
                ods_value = record.values.get(ods_column, "")
                long_text_values.append(
                    (csv_column, ods_column, csv_value, ods_value)
                )
                if not _values_match(
                    record.sheet, ods_column, csv_value, ods_value
                ):
                    differences.append((csv_column, ods_column, csv_value, ods_value))

            if differences:
                difference_count += 1
                print(
                    f"\n{record.values[NAME_COLUMN]} "
                    f"({record.sheet}, row {record.row_number})"
                )
                for csv_column, ods_column, csv_value, ods_value in differences:
                    label = (
                        "Long text"
                        if (csv_column, ods_column) in long_text_pairs
                        else ods_column
                    )
                    print(
                        f"  {label} [{csv_column} -> {ods_column}]: "
                        f"CSV={csv_value!r}; ODS={ods_value!r}"
                    )

            replace_pairs = dict(mapping["columns"])
            for csv_column, ods_column in long_text_columns:
                replace_pairs.setdefault(csv_column, ods_column)
            replaced_pairs = {
                (csv_column, ods_column)
                for csv_column, ods_column in replace_pairs.items()
                if csv_column in replace_columns or ods_column in replace_columns
            }
            for csv_column, ods_column in replaced_pairs:
                csv_value = csv_row.get(csv_column, "")
                if csv_value and csv_value != record.values.get(ods_column, ""):
                    _set_cell_text(
                        record.row,
                        headers_by_sheet[record.sheet][ods_column],
                        csv_value,
                    )
                    record.values[ods_column] = csv_value
                    replaced_fields += 1

            for csv_column, ods_column, csv_value, ods_value in long_text_values:
                if (
                    (csv_column, ods_column) not in replaced_pairs
                    and csv_value
                    and not record.values.get(ods_column, "")
                ):
                    print(
                        f"WARNING: Long text column '{ods_column}' is empty in "
                        f"ODS for '{record.values[NAME_COLUMN]}' "
                        f"({record.sheet}, row {record.row_number}); "
                        "inserting the CSV value."
                    )
                    _set_cell_text(
                        record.row,
                        headers_by_sheet[record.sheet][ods_column],
                        csv_value,
                    )
                    record.values[ods_column] = csv_value
                    filled_long_text_fields += 1

    with ZipFile(ods_file, "r") as source_archive, ZipFile(
        output_file, "w"
    ) as output_archive:
        updated_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        for entry in source_archive.infolist():
            data = updated_xml if entry.filename == "content.xml" else source_archive.read(entry)
            output_archive.writestr(entry, data)

    print(
        f"\nCompared {len(CSV_TO_ODS)} CSV files; "
        f"skipped {len(SKIPPED_CSV_FILES)} CSV files without matching ODS sheets: "
        f"{difference_count} items with differences, "
        f"{replaced_fields} configured fields replaced, "
        f"{filled_long_text_fields} long-text fields inserted, "
        f"{unmatched_count} unmatched CSV rows."
    )
    print(f"Updated workbook saved to: {output_file}")


def main() -> None:
    with open(LOG_FILE, 'w') as file:
        sys.stdout = file  # Redirect output to file

        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--csv-dir", type=Path, default=CSV_DIRECTORY)
        parser.add_argument("--ods-file", type=Path, default=ODS_FILE)
        parser.add_argument("--output-file", type=Path, default=OUTPUT_FILE)
        parser.add_argument(
            "--replace-columns",
            nargs="+",
            default=DEFAULT_REPLACE_COLUMNS,
            metavar="COLUMN",
            help=(
                "replace these ODS columns with non-empty CSV values; "
                "defaults to 効果"
            ),
        )
        args = parser.parse_args()

        if not args.ods_file.is_file():
            parser.error(f"ODS file not found: {args.ods_file}")
        if not args.csv_dir.is_dir():
            parser.error(f"CSV directory not found: {args.csv_dir}")
        input_files = {args.ods_file.resolve()}
        input_files.update(
            (args.csv_dir / csv_filename).resolve()
            for csv_filename in (*CSV_TO_ODS, *SKIPPED_CSV_FILES)
        )
        if args.output_file.resolve() in input_files:
            parser.error("--output-file must not overwrite an input file.")
        missing_csv_files = [
            filename
            for filename in (*CSV_TO_ODS, *SKIPPED_CSV_FILES)
            if not (args.csv_dir / filename).is_file()
        ]
        if missing_csv_files:
            parser.error(f"CSV files not found: {', '.join(missing_csv_files)}")

        _compare(
            args.csv_dir,
            args.ods_file,
            args.output_file,
            tuple(args.replace_columns),
        )
    
    sys.stdout = sys.__stdout__  # Restore stdout


if __name__ == "__main__":
    main()
