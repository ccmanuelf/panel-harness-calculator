"""The wire-list grid (SPEC AC27): the server reads a list for the grid exactly as a run reads it, marks the cells to
check, and the text the page writes back from the grid (frontend/src/lib/wiregrid.ts serialize) is read by a run as the
same rows, the one changed cell aside, so no figure moves. The texts come from the page's own code, through the fixture
both sides check (frontend/tests/fixtures/wire-grid.json)."""

import base64
import dataclasses
import hashlib
import io
import json
from pathlib import Path

import pytest
from openpyxl import Workbook
from test_api import call

from app.engine.calc import calculate
from app import words
from app.engine.wirelist import (COLUMNS, WireListError, _norm, left_out, parse_text, parse_xlsx, table_of, text_table,
                                xlsx_table)
from app.settings_store import seed_settings

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "frontend" / "tests" / "fixtures" / "wire-grid.json").read_text())
CASES = {c["name"]: c for c in FIXTURE["cases"]}
SAMPLE = "the sample cabinet"


def source_of(case: dict) -> str:
    return (ROOT / case["source_file"]).read_text() if "source_file" in case else case["source"]


def fields(rows) -> list[dict]:
    """Every field of each row a run counts with, its raw cells aside (a column added by the grid is a new raw key)."""
    return [{f.name: getattr(r, f.name) for f in dataclasses.fields(r) if f.name != "raw"} | {"blank": r.is_empty()}
            for r in rows]


def joined(table: dict) -> str:
    """The page's text for a table whose cells need no quotes: the cells joined by tabs, the header first (padded to
    two cells), a blank row as an empty line. The fixture holds only its SHA-256 for a long list."""
    cells = [c for row in [table["header"], *table["rows"]] for c in row]
    assert not any(ch in c for c in cells for ch in '\t"\r\n')
    header = table["header"] + [""] * (2 - len(table["header"]))
    lines = ["\t".join(header), *("" if all(c == "" for c in r) else "\t".join(r) for r in table["rows"])]
    return "\n".join(lines) + "\n"


def edited(table: dict, edits: list) -> dict:
    out = {"header": list(table["header"]), "columns": dict(table["columns"]), "rows": [list(r) for r in table["rows"]]}
    for row, key, value in edits:
        at = out["columns"][key]  # the long cases edit a column the list has
        cells = out["rows"][row - 1]
        cells.extend([""] * (at + 1 - len(cells)))
        cells[at] = value
    return out


def text_of(case: dict) -> str:
    if "text" in case:
        return case["text"]
    base = CASES[case["from"]]["table"] if "from" in case else case["table"]
    text = joined(edited(base, case.get("edits", [])))
    assert hashlib.sha256(text.encode()).hexdigest() == case["text_sha256"]
    return text


def figures(text: str) -> dict:
    s = seed_settings()
    s["method_by_product"]["value"]["standard"] = "formboard"
    return calculate(parse_text(text), s, product_type="standard", demand=4, plan_year=2027, labeling="customer_file",
                     cutting="manual", headcount={"Engineering": 1, "Formboard area": 1, "Panel area": 1})


def test_both_sides_take_the_same_headers():
    assert FIXTURE["headers"] == {k: list(v) for k, v in COLUMNS.items()}


@pytest.mark.parametrize("name", [n for n, c in CASES.items() if "edits" not in c])
def test_the_grid_shows_each_row_as_a_run_reads_it_and_its_text_reads_back_the_same(name):
    case = CASES[name]
    source = source_of(case)
    read = table_of(text_table(source))
    assert {k: read[k] for k in ("header", "columns", "rows")} == case["table"]
    assert fields(parse_text(text_of(case))) == fields(parse_text(source))


def test_the_sample_written_back_from_the_grid_gives_every_figure_it_gave():
    case = CASES[SAMPLE]
    assert figures(text_of(case)) == figures(source_of(case))
    back = CASES["the sample cabinet with row 37's gauge cleared, then typed back as 18"]
    assert figures(text_of(back)) == figures(source_of(case))


def test_a_cleared_gauge_leaves_its_row_out_and_marks_that_cell_alone():
    case = CASES["the sample cabinet with row 37's gauge cleared"]
    before, after = fields(parse_text(source_of(CASES[SAMPLE]))), fields(parse_text(text_of(case)))
    assert [i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b] == [36]
    assert (before[36]["gauge"], after[36]["gauge"]) == ("18", "")
    assert table_of(text_table(text_of(case)))["marks"] == [{"row": 37, "column": "gauge", "problem": "no_gauge"}]
    assert {"row": 37, "reason": "no gauge"} in figures(text_of(case))["ignored_rows"]


def test_a_cell_typed_in_a_column_the_list_lacked_adds_the_column():
    case = CASES["the edge list with a Color typed where it had no Color column"]
    before = fields(parse_text(source_of(CASES[case["from"]])))
    after = fields(parse_text(text_of(case)))
    assert after[0]["color"] == "BLU"
    assert after[1:] == before[1:] and {**after[0], "color": ""} == before[0]


def test_a_list_typed_into_the_empty_grid_reads_as_typed_and_its_bad_cell_is_marked():
    text = text_of(CASES["a list typed into the empty grid"])
    with pytest.raises(WireListError, match="Row 3: Route inside is not a number"):
        parse_text(text)
    read = table_of(text_table(text))
    assert read["marks"] == [{"row": 3, "column": "route_inside", "problem": "not_a_number"}]
    assert read["rows"][1] == []
    rows = parse_text(text.replace("\tx", "\t3"))
    assert [(r.from_device, r.to_device, r.gauge, r.qty, r.route_inside) for r in rows] == [
        ("TB1", "K1", "18", 2.0, 4.5), ("", "", "", None, None), ("TB2", "GND", "14", None, 3.0)]


def test_the_marks_are_the_rows_the_count_leaves_out_and_the_numbers_it_cannot_read():
    text = ("From device,To device,Gauge,Qty,Route inside,Route outside\n"
            "A,B,18,1,2,\n"
            "A,B,,1,2,\n"  # no gauge
            ",,18,1,2,\n"  # no devices
            "A,B,18,0,2,\n"  # a quantity of 0
            "A,B,18,-1,2,\n"  # less than 0
            "\n"  # a blank row: left out, but nothing in it to mark
            "A,B,18,two,2,1 ft\n")  # two numbers the run can't read
    read = table_of(text_table(text))
    assert read["marks"] == [
        {"row": 2, "column": "gauge", "problem": "no_gauge"},
        {"row": 3, "column": "from_device", "problem": "no_devices"},
        {"row": 3, "column": "to_device", "problem": "no_devices"},
        {"row": 4, "column": "qty", "problem": "qty_zero"},
        {"row": 5, "column": "qty", "problem": "qty_zero"},
        {"row": 7, "column": "qty", "problem": "not_a_number"},
        {"row": 7, "column": "route_outside", "problem": "not_a_number"},
    ]
    good = parse_text(text.replace("two,2,1 ft", "2,2,1"))
    s = seed_settings()
    s["method_by_product"]["value"]["standard"] = "formboard"
    r = calculate(good, s, product_type="standard", demand=1, plan_year=2027, labeling="customer_file",
                  cutting="manual")
    assert [g["row"] for g in r["ignored_rows"]] == [2, 3, 4, 5, 6]


def test_a_list_missing_a_column_names_it_and_marks_no_row():
    read = table_of(text_table("From device,To device,Qty,Route inside\nA,B,1,2\nA,B,0,2\n"))
    assert (read["missing"], read["marks"]) == (["gauge"], [])
    assert read["rows"] == [["A", "B", "1", "2"], ["A", "B", "0", "2"]]


def test_the_grid_reads_an_xlsx_file_as_the_run_does():
    book = Workbook()
    for line in source_of(CASES["the guide's example"]).splitlines():
        book.active.append([float(c) if c.replace(".", "", 1).isdigit() else c for c in line.split(",")])
    buf = io.BytesIO()
    book.save(buf)
    with xlsx_table(buf.getvalue()) as sheet:
        read = table_of(sheet)
    # The workbook's number as Python writes it (the workbook keeps 2.0 as 2), as the run's raw cell holds it.
    assert read["rows"][0][8] == "2"
    assert fields(parse_text(joined(read))) == fields(parse_xlsx(buf.getvalue()))


def test_the_route_reads_the_list_for_the_grid(server):
    text = source_of(CASES["the guide's example"])
    status, body = call(server, "POST", "/api/wire-list", {"format": "text", "content": text})
    assert status == 200
    assert body == table_of(text_table(text))
    status, body = call(server, "POST", "/api/wire-list", {"format": "text", "content": ""})
    assert (status, body["detail"]) == (422, "The wire list is empty.")
    status, body = call(server, "POST", "/api/wire-list?lang=es", {"format": "xlsx", "content": base64.b64encode(
        b"not a workbook").decode()})
    assert (status, body["detail"]) == (422, "El archivo no es un libro XLSX que se pueda leer.")


def test_a_workbook_that_opens_but_cannot_be_read_answers_422_as_a_run_does(server, monkeypatch):
    import contextlib

    import app.api

    @contextlib.contextmanager
    def unreadable(data):
        raise KeyError("a sheet part the workbook names but does not hold")
        yield  # pragma: no cover

    monkeypatch.setattr(app.api, "xlsx_table", unreadable)
    status, body = call(server, "POST", "/api/wire-list", {"format": "xlsx", "content": base64.b64encode(
        b"a workbook").decode()})
    assert (status, body["detail"]) == (422, "The uploaded file could not be read.")


def test_a_row_keeps_its_cells_past_a_header_with_no_name_for_them():
    # The grid adds a new column past such cells (wiregrid.ts withCell), so they keep their place.
    table = table_of(text_table("From device,To device,Gauge,Qty,Route inside,\nTB1,K1,14,2,4,BLU\n"))
    assert table["header"] == ["From device", "To device", "Gauge", "Qty", "Route inside"]
    assert table["rows"][0] == ["TB1", "K1", "14", "2", "4", "BLU"]


HEAD = "From device\tTo device\tGauge\tQty\tRoute inside\tRoute outside\n"


def test_a_decimal_comma_reads_as_a_decimal_and_thousands_as_thousands():
    """The audit of Jan 1, 2027: "2,5" was read as 25 ft with no word. Known answers, exact: "2,5" is 2.5 ft, "0,75"
    0.75, "1,234,567" 1,234,567 and "1,250.5" 1,250.5, as the page's own number fields read them (lib/run.ts numberOf);
    a point still reads as before."""
    text = HEAD + "A\tB\t14\t1\t2,5\t0,75\nA\tB\t14\t1\t1,234,567\t1,250.5\nA\tB\t14\t2\t3.5\t\n"
    rows = parse_text(text)
    assert [(r.route_inside, r.route_outside, r.qty) for r in rows] == [(2.5, 0.75, 1), (1234567, 1250.5, 1),
                                                                         (3.5, None, 2)]
    assert table_of(text_table(text))["marks"] == []


def test_a_comma_that_could_be_thousands_or_a_decimal_is_refused_and_marked():
    """ "1,200" could be 1,200 or 1.2, so it is never guessed: the run names the row and column, in the page's language
    too, and the grid marks that cell."""
    text = HEAD + "A\tB\t14\t1\t2\t\nA\tB\t14\t1,200\t2\t\n"
    with pytest.raises(WireListError, match=r"^Row 2: Qty '1,200' could be thousands or a decimal: write 1200 for "
                                            r"thousands or 1\.200 for a decimal\.$") as error:
        parse_text(text)
    assert words.say(str(error.value), "es") == ("Fila 2: en la columna Cantidad, '1,200' puede ser separador de miles "
                                                 "o coma decimal: escriba 1200 si son miles o 1.200 si es decimal.")
    assert table_of(text_table(text))["marks"] == [{"row": 2, "column": "qty", "problem": "ambiguous"}]


def test_a_route_below_zero_is_refused_and_a_qty_below_zero_still_leaves_its_row_out():
    """A negative route took wire away from the total; it now stops the run, named, and is marked in the grid. A Qty
    of 0 or less still leaves its row out, as before."""
    text = HEAD + "A\tB\t14\t1\t2\t-1\nA\tB\t14\t-1\t2\t\n"
    with pytest.raises(WireListError, match=r"^Row 1: Route outside is below zero \('-1'\)\.$") as error:
        parse_text(text)
    assert words.say(str(error.value), "es") == "Fila 1: la columna Ruta fuera es menor que cero ('-1')."
    assert table_of(text_table(text))["marks"] == [{"row": 1, "column": "route_outside", "problem": "negative"},
                                                   {"row": 2, "column": "qty", "problem": "qty_zero"}]
    (row,) = parse_text(HEAD + "A\tB\t14\t-1\t2\t\n")
    assert left_out(row) == "Qty is 0"


def test_a_list_headed_in_the_spanish_pages_words_reads_as_the_english_one():
    """The Spanish page names the columns "Dispositivo de origen", "Calibre", "Cantidad"...; a list headed with those
    names reads the same as one headed in English, figure for figure, and a missing column is named in Spanish."""
    es = json.loads((ROOT / "frontend" / "src" / "locales" / "es.json").read_text(encoding="utf-8"))["wireGrid"]["columns"]
    english = source_of(CASES[SAMPLE])
    header, rest = english.split("\n", 1)
    keys = list(COLUMNS)
    spanish = ",".join(es[k] for k in keys) + "\n" + rest
    assert header.lower().replace("_", " ").split(",") == [COLUMNS[k][0] for k in keys]
    assert fields(parse_text(spanish)) == fields(parse_text(english))
    for key, name in es.items():
        assert _norm(name) in COLUMNS[key], key
    with pytest.raises(WireListError) as error:
        parse_text("Dispositivo de origen,Calibre,Cantidad\nA,14,1\n")
    assert words.say(str(error.value), "es") == ("La lista de cables no tiene columna para: Dispositivo de destino, "
                                                 "Ruta dentro.")
    assert {en: es_name for en, es_name in words.COLUMNS_ES.items()} == {
        COLUMNS[k][0].capitalize(): es[k] for k in ("from_device", "to_device", "gauge", "qty", "route_inside",
                                                    "route_outside")}


def test_an_english_headed_list_reads_by_the_english_names_alone():
    """A list headed in English that also carries a column headed "Nivel", "Grupo" or "Destino" reads as it did before
    the Spanish names were added: those columns stay unread, and "Destino" before "To device" does not take its place."""
    text = ("Destino,From device,To device,Gauge,Qty,Route inside,Nivel,Grupo\n"
            "Dock 2,TB1,K1,14,1,2,Rack 3,Pallet 7\n")
    (row,) = parse_text(text)
    assert (row.to_device, row.level, row.group) == ("K1", "", "")
    plain = "From device,To device,Gauge,Qty,Route inside\nTB1,K1,14,1,2\n"
    assert fields(parse_text(text)) == fields(parse_text(plain))
    # A header with no required column in English is read by the Spanish names.
    (row,) = parse_text("Dispositivo de origen,Destino,Calibre,Cant,Ruta dentro,Nivel\nTB1,K1,14,1,2,3\n")
    assert (row.from_device, row.to_device, row.qty, row.level) == ("TB1", "K1", 1, "3")


def test_the_route_marks_an_ambiguous_comma_and_a_route_below_zero(server):
    """The grid's reading through the app: the two new marks come back from POST /api/wire-list as a run reads them."""
    body = {"format": "text", "content": HEAD + "A\tB\t14\t1,200\t2\t-1\n"}
    status, read = call(server, "POST", "/api/wire-list", body)[:2]
    assert status == 200, read
    assert read["marks"] == [{"row": 1, "column": "qty", "problem": "ambiguous"},
                             {"row": 1, "column": "route_outside", "problem": "negative"}]
