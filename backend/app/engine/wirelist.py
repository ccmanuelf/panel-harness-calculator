"""Reading a wire list: CSV, XLSX or pasted text, one row per wire or wire group."""

from __future__ import annotations

import csv
import io
import math
import re
import zipfile
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from types import MappingProxyType

FT_PER_M = 1 / 0.3048

# Column keys and the headers accepted for each (case and spacing ignored), in English, then the Spanish the Spanish
# page shows (and short forms). A header that names any required column in English is read by the English names alone,
# as before the Spanish ones were added, so a column of an English list headed "Nivel" or "Destino" stays unread;
# a header that names none in English is read by both (_index).
ENGLISH_COLUMNS: dict[str, tuple[str, ...]] = {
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
SPANISH_COLUMNS: dict[str, tuple[str, ...]] = {
    "from_device": ("dispositivo de origen", "origen"),
    "from_point": ("punto de origen",),
    "from_terminal": ("terminal de origen", "tipo de terminal de origen"),
    "to_device": ("dispositivo de destino", "destino"),
    "to_point": ("punto de destino",),
    "to_terminal": ("terminal de destino", "tipo de terminal de destino"),
    "gauge": ("calibre",),
    "qty": ("cantidad", "cant"),
    "route_inside": ("ruta dentro", "ruta interior"),
    "route_outside": ("ruta fuera", "ruta exterior"),
    "group": ("grupo",),
    "sub_bundle": ("submazo", "sub-mazo", "ramal"),
    "level": ("nivel",),
}
COLUMNS: dict[str, tuple[str, ...]] = {k: v + SPANISH_COLUMNS.get(k, ()) for k, v in ENGLISH_COLUMNS.items()}
TEXT_KEYS = ("from_device", "from_point", "from_terminal", "to_device", "to_point", "to_terminal", "gauge", "color",
             "group", "sub_bundle", "level")


MAX_ROWS = 20_000  # filled lines in one wire list, header aside; a panel's list is far smaller
MAX_LINES = 100_000  # lines read, blank ones included, so a list of blank lines can't run long
MAX_COLUMNS = 200
MAX_UNZIPPED_BYTES = 50_000_000  # an XLSX file is a zip; this caps what it may expand to


class WireListError(ValueError):
    """The wire list cannot be read; the message names what is wrong."""


@dataclass(slots=True)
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


# "2,5" is a decimal comma and "1,234,567" thousands, but "1,200" could be either, so it is never guessed: the row is
# refused until it is written without the comma or with a point (the same comma rule as the page's own number fields,
# lib/run.ts numberOf).
_AMBIGUOUS = re.compile(r"^-?\d{1,3},\d{3}$")
_DECIMAL_COMMA = re.compile(r"^-?\d+,\d+$")
_THOUSANDS = re.compile(r",(?=\d{3}(\D|$))")


class NumberError(WireListError):
    """A number cell the list can't be read with; ``problem`` says why: not_a_number, ambiguous or negative."""

    def __init__(self, message: str, problem: str) -> None:
        super().__init__(message)
        self.problem = problem


def _number(text: str, column: str, row: int, *, negative: bool = True) -> float | None:
    t = text.strip()
    if t == "":
        return None
    if _AMBIGUOUS.match(t):
        raise NumberError(f"Row {row}: {column} {t!r} could be thousands or a decimal: write {t.replace(',', '')} for "
                          f"thousands or {t.replace(',', '.')} for a decimal.", "ambiguous")
    t = t.replace(",", ".") if _DECIMAL_COMMA.match(t) else _THOUSANDS.sub("", t)
    try:
        number = float(t)
    except ValueError:
        number = math.nan
    if not math.isfinite(number):  # "nan", "inf" and "infinity" read as floats, and no count or length is either
        raise NumberError(f"Row {row}: {column} is not a number ({text.strip()!r}).", "not_a_number")
    if number < 0 and not negative:
        raise NumberError(f"Row {row}: {column} is below zero ({text.strip()!r}).", "negative")
    return number


def _blank(cells: Sequence) -> bool:
    return not any(c is not None and str(c).strip() for c in cells)


def _cell(c) -> str:
    """A cell as the reader keeps it: text as it came, a number or date as Python writes it, an empty cell as ""."""
    return "" if c is None else str(c)


def _lines(table: Iterable[Sequence]) -> tuple[Sequence, list[tuple[int, Sequence]]]:
    """The header and the filled lines under it, each with its data row number. Blank lines before the header are
    skipped; a blank line inside the list keeps its row number (the number of the next filled line counts it). Past
    MAX_LINES lines, blank ones included, the first blank line ends the list and a filled line is refused; more than
    MAX_ROWS filled lines are refused too, as soon as the reading gets there."""
    header: Sequence | None = None
    filled: list[tuple[int, Sequence]] = []  # (data row number under the header, cells)
    lines = count = 0
    first = 0  # the header's line
    for cells in table:
        lines += 1
        if _blank(cells):
            if lines > MAX_LINES:
                break
            continue
        if lines > MAX_LINES:
            raise WireListError(f"The wire list has more than {MAX_LINES:,} lines, blank lines included.")
        count += 1
        if count > MAX_ROWS + 1:
            raise WireListError(f"The wire list has more than {MAX_ROWS:,} lines.")
        if header is None:
            header, first = cells, lines
        else:
            filled.append((lines - first, cells))
    if header is None:
        raise WireListError("The wire list is empty.")
    return header, filled


def _index(header: Sequence) -> dict[str, int]:
    """Each known column's place in the header: the first header that names it. The English names come first; only a
    header that names no required column in English is read by the Spanish names too (ENGLISH_COLUMNS)."""
    names = [_norm(_cell(h)) for h in header]

    def found(columns: dict[str, tuple[str, ...]]) -> dict[str, int]:
        index: dict[str, int] = {}
        for key, accepted in columns.items():
            for i, h in enumerate(names):
                if h in accepted:
                    index[key] = i
                    break
        return index

    index = found(ENGLISH_COLUMNS)
    if any(key in index for key in REQUIRED):
        return index
    return found(COLUMNS)


REQUIRED = ("from_device", "to_device", "gauge", "qty", "route_inside")


def _row(n: int, cells: Sequence, index: dict[str, int], factor: float, bad=None) -> Row:
    """One filled line as a row. A number cell the list can't be read with (not a number, a comma that could be
    thousands or a decimal mark, a route below zero) raises, or, with ``bad``, is passed to it (``bad(key, error)``) and
    read as blank."""
    raw = {k: ("" if i >= len(cells) or cells[i] is None else str(cells[i])) for k, i in index.items()}
    row = Row(number=n, raw=raw)
    for key in TEXT_KEYS:
        setattr(row, key, raw.get(key, "").strip())
    row.gauge = _gauge(row.gauge)
    for key, label in (("qty", "Qty"), ("route_inside", "Route inside"), ("route_outside", "Route outside")):
        try:
            # A Qty of 0 or less leaves its row out (left_out); a route below zero would take wire away, so it stops.
            value = _number(raw.get(key, ""), label, n, negative=key == "qty")
        except WireListError as error:
            if bad is None:
                raise
            bad(key, error)
            value = None
        setattr(row, key, value if value is None or key == "qty" else value * factor)
    return row


def rows_from_table(table: Iterable[Sequence], length_unit: str = "ft") -> list[Row]:
    """Turn a table (header first, read line by line) into rows. Lengths arrive in ``length_unit`` and are kept in
    feet. Blank lines before the header are skipped; a blank line inside the list keeps its row number (it is listed
    as ignored) and costs one small row with no cells; blank lines at the end make no rows. The line limits are
    _lines' own."""
    if length_unit not in ("ft", "m"):
        raise WireListError(f"Unknown length unit {length_unit!r}: use ft or m.")
    header, filled = _lines(table)
    index = _index(header)
    missing = [COLUMNS[k][0] for k in REQUIRED if k not in index]
    if missing:
        raise WireListError("The wire list has no column for: " + ", ".join(m.capitalize() for m in missing) + ".")
    factor = FT_PER_M if length_unit == "m" else 1.0
    no_cells = MappingProxyType({k: "" for k in index})  # what a blank line holds, shared by every blank row
    rows: list[Row] = []
    for n, cells in filled:
        rows.extend(Row(number=b, raw=no_cells) for b in range(len(rows) + 1, n))  # the blank lines before this one
        rows.append(_row(n, cells, index, factor))
    while rows and rows[-1].is_empty():
        rows.pop()
    return rows


def left_out(row: Row) -> str | None:
    """Why the count leaves a row out (blank template rows are not data), or None for a row it counts."""
    if row.is_empty():
        return "blank row"
    if not row.gauge:
        return "no gauge"
    if not row.from_device and not row.to_device:
        return "no devices"
    if row.qty is not None and row.qty <= 0:
        return "Qty is 0"
    return None


# The cells a left-out row is marked on in the wire-list grid, by its reason.
LEFT_OUT_CELLS = {"no gauge": ("gauge", "no_gauge"), "no devices": (("from_device", "to_device"), "no_devices"),
                  "Qty is 0": ("qty", "qty_zero")}


def _trimmed(cells: Sequence) -> list[str]:
    out = [_cell(c) for c in cells]
    while out and not out[-1].strip():
        out.pop()
    return out


def table_of(table: Iterable[Sequence]) -> dict:
    """The wire list as the grid on the page shows it, read the way rows_from_table reads it: the header's cells, each
    known column's place, every data line's cells as text (row n is line n under the header, a blank line inside the
    list as no cells, blank lines at the end left off), the required columns the header lacks, and the cells to mark:
    a number cell the list can't be read with (not a number, a comma that could be thousands or a decimal mark, a
    route below zero: the list can't be read until it is fixed), and the cell that leaves a row out
    of the count (no gauge, no devices, a Qty of 0 or less). With a required column missing no row is counted, so only
    the missing columns are named. The line limits raise as rows_from_table's do."""
    header, filled = _lines(table)
    index = _index(header)
    missing = [k for k in REQUIRED if k not in index]
    rows: list[list[str]] = []
    marks: list[dict] = []
    for n, cells in filled:
        rows.extend([] for _ in range(len(rows) + 1, n))
        rows.append(_trimmed(cells))
        found: list[tuple[str, str]] = []
        row = _row(n, cells, index, 1.0, bad=lambda key, error: found.append((key, error.problem)))
        marks.extend({"row": n, "column": key, "problem": problem} for key, problem in found)
        if missing:
            continue
        reason = left_out(row)
        if reason in LEFT_OUT_CELLS:
            keys, problem = LEFT_OUT_CELLS[reason]
            for key in (keys,) if isinstance(keys, str) else keys:
                marks.append({"row": n, "column": key, "problem": problem})
    return {"header": _trimmed(header), "columns": index, "rows": rows, "missing": missing, "marks": marks}


def text_table(text: str) -> Iterable[Sequence]:
    """Pasted text or a CSV file as lines of cells: tab-separated when the first line has a tab, else
    comma-separated. Read line by line, so the line limits stop a long text early."""
    text = text.lstrip("\ufeff")
    first = text.split("\n", 1)[0]
    delimiter = "\t" if "\t" in first else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    try:
        yield from reader
    except csv.Error:
        raise WireListError("The wire list could not be read as comma- or tab-separated text.") from None


def parse_text(text: str, length_unit: str = "ft") -> list[Row]:
    """Pasted text or a CSV file (text_table)."""
    return rows_from_table(text_table(text), length_unit)


@contextmanager
def xlsx_table(data: bytes) -> Iterator[Iterable[Sequence]]:
    """The first sheet of an XLSX file, as lines of cells. The reader fills a gap between rows with empty rows, so it
    reads no further than one line past MAX_LINES, which is enough for _lines to end the list there or name the
    limit."""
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
    try:
        yield book.worksheets[0].iter_rows(values_only=True, max_col=MAX_COLUMNS, max_row=MAX_LINES + 1)
    finally:
        book.close()


def parse_xlsx(data: bytes, length_unit: str = "ft") -> list[Row]:
    """The first sheet of an XLSX file (xlsx_table)."""
    with xlsx_table(data) as table:
        return rows_from_table(table, length_unit)
