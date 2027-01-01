"""Limits on what a wire list, a setting and a request may hold, with the demo off (they apply everywhere): a list's
lines, blank ones included, are capped while it is read (past the cap a blank line ends the list and a filled one is
refused); blank lines make no rows; a count or a length is a finite number; a list the CSV reader can't read is a
422; a setting holds finite numbers; a chunked body over the limit is a 413. Two apply on the public demo only, each
checked both ways: stored row warnings are capped, and a setting that sizes a loop keeps its bounds for a one-run
change. None of them changes a figure for a normal list."""

import http.client
import io
import json
import math
import time
from pathlib import Path

import pytest
from openpyxl import Workbook
from openpyxl.styles import Font

from app.engine import wirelist
from app.engine.calc import calculate
from app.engine.wirelist import WireListError, parse_text, parse_xlsx
from app.settings_store import seed_settings

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"
SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "sample-control-cabinet.csv"  # 500 wires
HEADER = "From device,To device,Gauge,Qty,Route inside"
MAX_LINES = 100_000  # the README's limits, as the README states them
MAX_ROW_WARNINGS = 200


def call(server, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection(*server, timeout=120)
    try:
        conn.request(method, path, body=None if body is None else json.dumps(body),
                     headers={"content-type": "application/json", **(headers or {})})
        response = conn.getresponse()
        data = response.read()
        kind = response.getheader("content-type", "")
        return response.status, (json.loads(data) if kind.startswith("application/json") and data else data)
    finally:
        conn.close()


def run_body(content: str, **extra):
    body = {"name": "Limits", "product_type": "standard", "demand": 4, "plan_year": 2027,
            "headcount": {"Engineering": 1, "Formboard area": 1, "Panel area": 1}, "estimated_elevations": 2,
            "labeling": "customer_file", "cutting": "manual", "length_unit": "ft",
            "wire_list": {"format": "text", "content": content, "filename": "limits.csv"},
            "overrides": {"method_by_product": {"standard": "formboard"}}}
    body.update(extra)
    return body


def settings():
    s = seed_settings()
    s["method_by_product"]["value"]["standard"] = "formboard"
    return s


def run(rows):
    return calculate(rows, settings(), product_type="standard", demand=4, plan_year=2027, labeling="customer_file",
                     cutting="manual", headcount={"Engineering": 1, "Formboard area": 1, "Panel area": 1},
                     estimated_elevations=2)


# ----- the wire list -------------------------------------------------------------------------------------------------

def test_a_filled_line_past_the_total_line_limit_is_refused_blank_lines_counted(server):
    text = HEADER + "\n" + "\n" * (MAX_LINES - 1) + "A,B,14,1,2\n"  # the filled line is line 100,001
    with pytest.raises(WireListError, match=r"more than 100,000 lines, blank lines included"):
        parse_text(text)
    status, body = call(server, "POST", "/api/preview?lang=es", run_body(text))
    assert (status, body["detail"]) == (422, "La lista de cables tiene más de 100,000 líneas, contando las líneas en "
                                             "blanco.")


def test_blank_lines_make_no_rows_and_leave_the_figures_as_they_were(monkeypatch):
    made = []

    class Counted(wirelist.Row):
        __slots__ = ()

        def __init__(self, *args, **kwargs):
            made.append(1)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(wirelist, "Row", Counted)
    plain = EXAMPLE.read_text()
    padded = "\n" * 40_000 + plain + "\n" * 40_000 + ",,,,,,\n" * 10_000
    rows = parse_text(padded)
    assert len(rows) == len(parse_text(plain)) == len(made) // 2  # one row per line of the list, none for the 90,000
    monkeypatch.undo()
    assert run(parse_text(padded)) == run(parse_text(plain))


def test_a_blank_line_inside_the_list_keeps_its_row_number():
    lines = EXAMPLE.read_text().splitlines()
    rows = parse_text("\n".join([lines[0], lines[1], "", ",,,", lines[2]]) + "\n")
    assert [r.number for r in rows] == [1, 2, 3, 4] and rows[1].is_empty() and rows[2].is_empty()
    assert run(rows)["ignored_rows"] == [{"row": 2, "reason": "blank row", "to_row": 3}]


def test_leading_blank_lines_are_skipped_in_one_pass():
    text = "\n" * (MAX_LINES - 10) + EXAMPLE.read_text()
    start = time.monotonic()
    rows = parse_text(text)
    assert time.monotonic() - start < 3  # stripped one line at a time, this took tens of seconds
    assert len(rows) == len(parse_text(EXAMPLE.read_text()))


@pytest.mark.parametrize("qty", ["nan", "NaN", "inf", "-inf", "Infinity"])
def test_a_quantity_that_is_not_a_finite_number_is_refused(server, qty):
    text = f"{HEADER}\nA,B,14,{qty},2\n"
    with pytest.raises(WireListError, match=r"Row 1: Qty is not a number"):
        parse_text(text)
    status, body = call(server, "POST", "/api/preview?lang=es", run_body(text))
    assert (status, body["detail"]) == (422, f"Fila 1: la columna Cantidad no es un número ('{qty}').")


def test_text_the_csv_reader_cannot_read_is_a_422(server):
    text = f'{HEADER}\nA,B,14,1,"{"x" * 200_000}"\n'  # a cell past the CSV reader's field limit
    status, body = call(server, "POST", "/api/preview", run_body(text))
    assert (status, body["detail"]) == (422, "The wire list could not be read as comma- or tab-separated text.")
    status, body = call(server, "POST", "/api/preview?lang=es", run_body(text))
    assert (status, body["detail"]) == (422, "La lista de cables no se pudo leer como texto separado por comas o por "
                                             "tabuladores.")


def workbook(lines, *, cell=None, value=None, styled=False) -> bytes:
    book, buf = Workbook(), io.BytesIO()
    for cells in lines:
        book.active.append(cells)
    if cell:
        target = book.active.cell(row=cell, column=1, value=value)
        if styled:
            target.font = Font(bold=True)  # a formatted cell with nothing in it
    book.save(buf)
    return buf.getvalue()


def test_an_xlsx_filled_line_past_the_line_limit_is_refused():
    data = workbook([HEADER.split(","), ["A", "B", "14", 1, 2]], cell=MAX_LINES + 1, value="stray")
    with pytest.raises(WireListError, match=r"more than 100,000 lines, blank lines included"):
        parse_xlsx(data)


def test_the_first_blank_line_past_the_line_limit_ends_the_list_without_filling_the_gap():
    data = workbook([HEADER.split(","), ["A", "B", "14", 1, 2]], cell=MAX_LINES + 20_000, value="stray")
    start = time.monotonic()
    rows = parse_xlsx(data)
    assert time.monotonic() - start < 10
    assert [(r.number, r.from_device) for r in rows] == [(1, "A")]  # the list ends at line 100,001, which is blank


def test_formatted_empty_rows_far_below_a_normal_xlsx_list_read_as_before():
    lines = [line.split(",") for line in SAMPLE.read_text().splitlines()]
    plain = run(parse_xlsx(workbook(lines)))
    assert run(parse_xlsx(workbook(lines, cell=150_000, styled=True))) == plain == run(parse_text(SAMPLE.read_text()))


def test_blank_lines_far_below_a_normal_text_list_read_as_before():
    text = SAMPLE.read_text()
    assert run(parse_text(text + "\n" * 150_000)) == run(parse_text(text))
    assert run(parse_text(text + ",,,,\n" * 150_000)) == run(parse_text(text))


def test_an_xlsx_list_reads_as_its_csv_does():
    lines = [line.split(",") for line in EXAMPLE.read_text().splitlines()]
    book, buf = Workbook(), io.BytesIO()
    for cells in lines:
        book.active.append(cells)
    book.save(buf)
    assert run(parse_xlsx(buf.getvalue())) == run(parse_text(EXAMPLE.read_text()))


# ----- what a result stores ------------------------------------------------------------------------------------------

# Gauge 99 is not in the wire master and no row has a group: two warnings a row, 600 in all.
MANY_WARNINGS = HEADER + "\n" + "".join(f"A{n},B{n},99,1,2\n" for n in range(1, 301))


def test_locally_a_result_keeps_every_row_warning_on_screen_and_in_its_exports(server):
    result = run(parse_text(MANY_WARNINGS))
    assert len([w for w in result["warnings"] if w["row"] is not None]) == 600
    assert not any(w["message"].startswith("Row warnings not listed") for w in result["warnings"])
    status, view = call(server, "POST", "/api/runs", run_body(MANY_WARNINGS))
    assert status == 201 and len([w for w in view["result"]["warnings"] if w["row"] is not None]) == 600
    status, csv_text = call(server, "GET", f"/api/results/{view['id']}/export/csv")
    assert status == 200 and csv_text.count(b"is not in the wire master") == 300 and b"not listed" not in csv_text


def test_on_the_demo_stored_row_warnings_stop_at_200_with_a_count_of_the_rest(site, tmp_path):
    from conftest import serving
    from test_public_demo import DEMO_HOST, Browser

    from app.main import create_app

    with serving(create_app(site, f"sqlite:///{tmp_path / 'demo.db'}", demo=True, allowed_hosts=[DEMO_HOST])) as at:
        status, view = Browser(at).call("POST", "/api/runs", run_body(MANY_WARNINGS))
    assert status == 201
    warnings = view["result"]["warnings"]
    named = [w for w in warnings if w["row"] is not None]
    assert len(named) == MAX_ROW_WARNINGS and [w["row"] for w in named] == [n for n in range(1, 101) for _ in "ab"]
    assert {"row": None, "message": "Row warnings not listed: 400."} in warnings
    assert any(w["message"].startswith("Shipped estimates in use") for w in warnings)  # kept


def test_a_normal_list_keeps_every_warning():
    result = run(parse_text(EXAMPLE.read_text()))
    assert not any(w["message"].startswith("Row warnings not listed") for w in result["warnings"])


# ----- settings ------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("weeks", [0, 53, 1e9])
def test_on_the_demo_ramp_weeks_outside_their_bounds_are_refused_for_one_run(site, tmp_path, weeks):
    from conftest import serving
    from test_public_demo import DEMO_HOST, Browser

    from app.main import create_app

    body = run_body(EXAMPLE.read_text(), overrides={"method_by_product": {"standard": "formboard"}, "ramp_weeks": weeks})
    with serving(create_app(site, f"sqlite:///{tmp_path / 'demo.db'}", demo=True, allowed_hosts=[DEMO_HOST])) as at:
        status, out = Browser(at).call("POST", "/api/preview", body)
        assert (status, out["detail"]) == (422, "Ramp weeks: the value must be from 1 to 52.")
        status, out = Browser(at).call("POST", "/api/runs?lang=es", body)
        assert (status, out["detail"]) == (422, "Semanas de arranque: el valor debe estar entre 1 y 52.")


def test_locally_ramp_weeks_past_the_demos_bounds_run_and_save(site, tmp_path):
    from conftest import serving

    from app.main import create_app

    with serving(create_app(site, f"sqlite:///{tmp_path / 'local.db'}", demo=False)) as at:
        status, view = call(at, "POST", "/api/preview", run_body(EXAMPLE.read_text(), overrides={
            "method_by_product": {"standard": "formboard"}, "ramp_weeks": 53}))
        assert status == 200 and len(view["result"]["ramp"]) == 53
        status, _ = call(at, "PUT", "/api/settings", {"changes": {"ramp_weeks": {"value": 60}}})
        assert status == 200
        status, view = call(at, "POST", "/api/preview", run_body(EXAMPLE.read_text()))
        assert status == 200 and len(view["result"]["ramp"]) == 60


@pytest.mark.parametrize("weeks", [1, 5, 52])
def test_ramp_weeks_inside_their_bounds_still_run(server, weeks):
    status, view = call(server, "POST", "/api/preview", run_body(EXAMPLE.read_text(), overrides={
        "method_by_product": {"standard": "formboard"}, "ramp_weeks": weeks}))
    assert status == 200 and len(view["result"]["ramp"]) == weeks


def test_every_shipped_bound_holds_its_default():
    for key, entry in seed_settings().items():
        if "min" in entry:
            assert entry["min"] <= entry["value"] <= entry["max"], key


@pytest.mark.parametrize("change", [{"hours_per_week": {"Panel area": "NaN"}},
                                    {"mounting_layout_elevations": {"standard": "Infinity"}},
                                    {"wire_waste_percent": {"standard": "-Infinity"}}])
def test_a_number_that_is_not_finite_is_refused_anywhere_in_a_setting(server, change):
    (key, value), = change.items()
    (inner, word), = value.items()
    for path, payload in (("/api/preview", {"overrides": {"method_by_product": {"standard": "formboard"},
                                                          key: {inner: 0}}}),
                          ("/api/settings", {"changes": {key: {"value": {inner: 0}}}})):
        body = run_body(EXAMPLE.read_text()) | payload if path == "/api/preview" else payload
        text = json.dumps(body).replace(f'"{inner}": 0', f'"{inner}": {word}')
        conn = http.client.HTTPConnection(*server, timeout=60)
        conn.request("POST" if path == "/api/preview" else "PUT", path, body=text,
                     headers={"content-type": "application/json"})
        response = conn.getresponse()
        detail = json.loads(response.read())["detail"]
        conn.close()
        assert response.status == 422 and detail.endswith(": a number must be finite."), (path, detail)


# ----- the request ---------------------------------------------------------------------------------------------------

def test_a_chunked_body_over_the_limit_is_a_413(server):
    chunk = b" " * 1_000_000
    conn = http.client.HTTPConnection(*server, timeout=60)
    conn.request("POST", "/api/preview?lang=es", body=iter([chunk] * 12 + [b" " * 1000]), encode_chunked=True,
                 headers={"content-type": "application/json", "transfer-encoding": "chunked"})
    response = conn.getresponse()
    body = json.loads(response.read())
    conn.close()
    assert (response.status, body["detail"]) == (413, "La solicitud pasa de 12 MB.")


def test_a_chunked_body_under_the_limit_is_read_whole(server):
    text = json.dumps(run_body(EXAMPLE.read_text())).encode()
    conn = http.client.HTTPConnection(*server, timeout=60)
    conn.request("POST", "/api/preview", body=iter([text[:100], text[100:]]), encode_chunked=True,
                 headers={"content-type": "application/json", "transfer-encoding": "chunked"})
    response = conn.getresponse()
    view = json.loads(response.read())
    conn.close()
    assert response.status == 200
    assert math.isclose(view["result"]["total_minutes"], 224.994441, abs_tol=1e-6)  # the SPEC's known answer
