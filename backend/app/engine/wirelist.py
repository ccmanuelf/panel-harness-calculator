"""Reading a wire list: CSV, XLSX or pasted text, one row per wire or wire group."""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass, field

FT_PER_M = 1 / 0.3048

# Column keys and the headers accepted for each (case and spacing ignored).
COLUMNS: dict[str, tuple[str, ...]] = {
    "from_device": ("from device", "from"),
    "from_point": ("from point",),
    "from_terminal": ("from terminal type", "from terminal"),
    "to_device": ("to device", "to"),
    "to_point": ("to point",),
    "to_terminal": ("to terminal type", "to terminal"),
    "gauge": ("gauge", "awg"),
    "color": ("color",),
    "qty": ("qty", "quantity"),
    "route_inside": ("route inside", "inside"),
    "route_outside": ("route outside", "outside"),
    "group": ("group",),
    "sub_bundle": ("sub-bundle", "sub bundle", "subbundle"),
    "level": ("level",),
}
TEXT_KEYS = ("from_device", "from_point", "from_terminal", "to_device", "to_point", "to_terminal", "gauge", "color",
             "group", "sub_bundle", "level")


MAX_ROWS = 20_000  # filled lines in one wire list, header aside; a panel's list is far smaller
MAX_COLUMNS = 200
MAX_UNZIPPED_BYTES = 50_000_000  # an XLSX file is a zip; this caps what it may expand to


class WireListError(ValueError):
    """The wire list cannot be read; the message names what is wrong."""


@dataclass
class Row:
    number: int  # 1-based data row number, as the user sees it under the header
    from_device: str = ""
    from_point: str = ""
    from_terminal: str = ""
    to_device: str = ""
    to_point: str = ""
    to_terminal: str = ""
    gauge: str = ""
    color: str = ""
    qty: float | None = None  # None = blank cell
    route_inside: float | None = None  # ft
    route_outside: float | None = None  # ft
    group: str = ""
    sub_bundle: str = ""
    level: str = ""
    raw: dict[str, str] = field(default_factory=dict)

    def is_empty(self) -> bool:
        return not any(v.strip() for v in self.raw.values())


def _norm(header: str) -> str:
    return " ".join(header.replace("_", " ").strip().lower().split())


def _gauge(text: str) -> str:
    t = text.strip().upper()
    for suffix in ("AWG", "GA"):
        if t.endswith(suffix):
            t = t[: -len(suffix)].strip()
    if t.endswith(".0"):
        t = t[:-2]
    return t


def _number(text: str, column: str, row: int) -> float | None:
    t = text.strip().replace(",", "")
    if t == "":
        return None
    try:
        return float(t)
    except ValueError:
        raise WireListError(f"Row {row}: {column} is not a number ({text.strip()!r}).") from None


def rows_from_table(table: list[list[str]], length_unit: str = "ft") -> list[Row]:
    """Turn a table (header first) into rows. Lengths arrive in ``length_unit`` and are kept in feet."""
    if length_unit not in ("ft", "m"):
        raise WireListError(f"Unknown length unit {length_unit!r}: use ft or m.")
    if sum(1 for r in table if any(str(c).strip() for c in r)) > MAX_ROWS + 1:
        raise WireListError(f"The wire list has more than {MAX_ROWS:,} lines.")
    while table and not any(c.strip() for c in table[0]):
        table = table[1:]
    if not table:
        raise WireListError("The wire list is empty.")
    header = [_norm(h) for h in table[0]]
    index: dict[str, int] = {}
    for key, names in COLUMNS.items():
        for i, h in enumerate(header):
            if h in names:
                index[key] = i
                break
    missing = [COLUMNS[k][0] for k in ("from_device", "to_device", "gauge", "qty", "route_inside") if k not in index]
    if missing:
        raise WireListError("The wire list has no column for: " + ", ".join(m.capitalize() for m in missing) + ".")
    factor = FT_PER_M if length_unit == "m" else 1.0
    rows: list[Row] = []
    for n, cells in enumerate(table[1:], start=1):
        raw = {k: (cells[i] if i < len(cells) else "") for k, i in index.items()}
        row = Row(number=n, raw={k: str(v) for k, v in raw.items()})
        for key in TEXT_KEYS:
            setattr(row, key, str(raw.get(key, "")).strip())
        row.gauge = _gauge(row.gauge)
        row.qty = _number(str(raw.get("qty", "")), "Qty", n)
        for key, label in (("route_inside", "Route inside"), ("route_outside", "Route outside")):
            value = _number(str(raw.get(key, "")), label, n)
            setattr(row, key, None if value is None else value * factor)
        rows.append(row)
    while rows and rows[-1].is_empty():
        rows.pop()
    return rows


def parse_text(text: str, length_unit: str = "ft") -> list[Row]:
    """Pasted text or a CSV file: tab-separated when the first line has a tab, else comma-separated."""
    text = text.lstrip("﻿")
    first = text.split("\n", 1)[0]
    delimiter = "\t" if "\t" in first else ","
    table = [list(r) for r in csv.reader(io.StringIO(text), delimiter=delimiter)]
    return rows_from_table(table, length_unit)


def parse_xlsx(data: bytes, length_unit: str = "ft") -> list[Row]:
    """The first sheet of an XLSX file."""
    from openpyxl import load_workbook

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            unzipped = sum(item.file_size for item in archive.infolist())
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl and zipfile raise several types for a bad file
        raise WireListError("The file is not a readable XLSX workbook.") from exc
    if unzipped > MAX_UNZIPPED_BYTES:
        book.close()
        raise WireListError("The workbook expands to more than 50 MB.")
    sheet = book.worksheets[0]
    table: list[list[str]] = []
    filled = 0
    for r in sheet.iter_rows(values_only=True, max_col=MAX_COLUMNS):
        cells = ["" if c is None else str(c) for c in r]
        filled += any(c.strip() for c in cells)
        table.append(cells)
        if filled > MAX_ROWS + 1:
            break  # one line past the limit is enough for rows_from_table to name it
    book.close()
    return rows_from_table(table, length_unit)
