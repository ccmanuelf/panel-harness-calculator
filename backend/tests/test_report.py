"""The PDF and XLSX reports: a cover with one line per answer, sections that each stand alone with their own math,
then the full tables; the XLSX math is live on named cells and lands on the same numbers as the page."""
import copy
import csv
import io
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from openpyxl import load_workbook
from pdftext import pdf_text

from app import exports, mathview
from app.access import strip_costs
from app.engine.calc import calculate
from app.engine.wirelist import parse_text
from app.settings_store import seed_settings

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"
SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "sample-control-cabinet.csv"


def saved_view(defaults_used: list | None = None, wire_list: Path = EXAMPLE, crew: str = "learning",
               job_units: int = 1) -> dict:
    s = seed_settings()
    s["method_by_product"]["value"]["standard"] = "formboard"
    r = calculate(parse_text(wire_list.read_text()), s, product_type="standard", demand=4, plan_year=2027,
                  labeling="customer_file", cutting="manual",
                  headcount={"Engineering": 1, "Formboard area": 1, "Panel area": 1}, estimated_elevations=2,
                  crew=crew, job_units=job_units)
    r["defaults_used"] = defaults_used if defaults_used is not None else [
        {"key": "plan_year", "value": 2027, "unit": ""}, {"key": "headcount:Panel area", "value": 1, "unit": "people"}]
    return {"id": 1, "name": "Example order 1", "created_at": "2026-12-19T23:00:00+00:00", "created_by": "Solo user",
            "settings_version": 2, "inputs": {}, "one_run_changes": {}, "differs_from_default": [], "result": r,
            "app_version": "1.1.0"}


def export(kind: str, lang: str = "en", units: str = "us", costs: bool = True, tz: str | None = None,
           view: dict | None = None) -> bytes:
    v = view or saved_view()
    body, _, _ = exports.export(kind, v if costs else strip_costs(copy.deepcopy(v)), units=units, lang=lang,
                                with_costs=costs, tz=tz)
    return body


def test_the_pdf_opens_on_a_cover_of_one_line_per_answer_each_linking_to_its_section() -> None:
    lines = pdf_text(export("pdf")).splitlines()
    cover = lines[:lines.index("Filled with defaults")]
    for n, (label, value) in enumerate((("Capacity", "29.81"), ("Labor per unit", "224.99"),
                                        ("Material per unit", "25.85"), ("Cost per unit", "67.98")), start=1):
        assert cover[cover.index(label) + 1] == value, label
        assert any(line.startswith(f"Section {n}, page ") for line in cover)
    assert "Limited by Formboard area; 0.2 people needed there" in cover


def test_the_defaults_are_named_on_the_cover() -> None:
    lines = pdf_text(export("pdf")).splitlines()
    at = lines.index("Filled with defaults")
    assert lines[at + 2:at + 6] == ["Plan year: ", "2027", "People, Panel area: ", "1 person assigned"]


def test_every_section_stands_alone_with_its_question_conditions_answer_chart_and_math() -> None:
    lines = pdf_text(export("pdf")).splitlines()
    text = " ".join(lines)
    for question in ("How many units a week can each area build", "How many minutes does one unit take",
                     "What wire, terminals and tie wraps does one unit use", "What does one unit cost"):
        assert question in text, question
    assert lines.count("Conditions") == 4 and lines.count("The math behind it") == 4
    assert "Units a week, by area" in lines and "Minutes per unit, by area" in lines
    assert lines.index("Appendix: full tables") > lines.index("Units a week, by area")


def test_an_everyday_user_gets_no_cost_section() -> None:
    text = pdf_text(export("pdf", costs=False))
    assert "Cost per unit" not in text and "cost" not in text.lower() and "rate" not in text.lower()
    book = load_workbook(io.BytesIO(export("xlsx", costs=False)))
    assert book.sheetnames[:5] == ["Summary", "Capacity", "Material per unit", "Labor per unit", "Inputs"]
    assert not any("cost" in n or "rate" in n or "price" in n for n in book.defined_names)


def test_the_pdf_speaks_spanish_in_usted() -> None:
    lines = pdf_text(export("pdf", lang="es")).splitlines()
    assert "Capacidad" in lines and "Mano de obra por unidad" in lines and "El cálculo detrás" in lines
    text = " ".join(lines)
    assert not re.search(r"\b(tu|tus|puedes|quieres|tienes)\b", text)


def test_the_xlsx_has_a_sheet_per_section_with_live_formulas_on_named_cells() -> None:
    book = load_workbook(io.BytesIO(export("xlsx")))
    assert book.sheetnames[:6] == ["Summary", "Capacity", "Material per unit", "Labor per unit", "Cost per unit",
                                   "Inputs"]
    assert all(len(n) <= 31 for n in book.sheetnames) and "Settings changed" in book.sheetnames
    # The full tables follow the sections' order: capacity (areas, ramp-up), material, labor, then the counts.
    full = [n for n in book.sheetnames if n in ("Areas", "Ramp-up", "Material", "Labor lines", "Counts from the wire list")]
    assert full == ["Areas", "Ramp-up", "Material", "Labor lines", "Counts from the wire list"]
    summary = book["Summary"]
    assert [summary.cell(r, 2).value for r in range(7, 11)] == ["=limit_units", "=wire_total", "=total_min",
                                                               "=unit_cost"]
    assert summary.cell(7, 5).hyperlink.location == "'Capacity'!A1"
    for code in ("demand", "people_a1", "h_unit_a1", "units_week_a2", "limit_units", "total_min", "wire_total",
                 "terms_total", "unit_cost"):
        assert code in book.defined_names, code
    formulas = {}
    for ws in book.worksheets:
        for row in ws.iter_rows(min_row=1):
            if len(row) > 5 and isinstance(row[2].value, str) and row[1].value and isinstance(row[3].value, str):
                formulas[row[2].value] = row[3].value
    assert formulas["units_week_a1"] == "=(((people_a1)*(hpw_a1))/(h_unit_a1))"
    assert formulas["people_needed_a1"].startswith("=(ROUNDUP(ROUND(")
    assert book["Capacity"]._charts and book["Labor per unit"]._charts
    areas = book["Areas"]
    assert areas.cell(2, 3).value == "=h_unit_a1" and areas.cell(2, 6).value == "=units_week_a1"
    assert book["Capacity"]["A3"].value.startswith("How many units a week")


def test_no_number_in_the_workbook_is_stored_as_text() -> None:
    book = load_workbook(io.BytesIO(export("xlsx")))
    as_text = [(ws.title, c.coordinate) for ws in book.worksheets for row in ws.iter_rows() for c in row
               if isinstance(c.value, str) and re.fullmatch(r"-?[\d,]+(\.\d+)?", c.value)]
    assert as_text == []


def test_the_reports_print_the_saved_time_on_the_readers_clock() -> None:
    meta = next(line for line in pdf_text(export("pdf", tz="America/Matamoros")).splitlines() if "Run on this computer" in line)
    assert "2026-12-19 17:00 CST" in meta and meta.rstrip().endswith("Wire in feet")
    meta = next(line for line in pdf_text(export("pdf", tz="../../etc/passwd")).splitlines() if "Run on this computer" in line)
    assert "UTC" in meta


def test_a_changed_table_setting_lists_only_what_changed() -> None:
    view = saved_view()
    s = seed_settings()
    before = s["methods"]["value"]
    after = copy.deepcopy(before)
    next(x for x in after["formboard"]["steps"] if x["id"] == "buzz_test")["minutes"] = 2.0
    view["differs_from_default"] = [{"key": "methods", "name": "Method tables", "default": before, "value": after,
                                     "one_run": True, "cost": False}]
    text = export("csv", view=view).decode("utf-8-sig")
    assert "Method tables › Formboard › Steps › Buzz test › Minutes" in text
    assert "One-run changes,Method tables" in text


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed here")
@pytest.mark.parametrize("units", ["us", "metric"])
@pytest.mark.parametrize("wire_list", [EXAMPLE, SAMPLE], ids=["example", "sample"])
@pytest.mark.parametrize("crew,job_units", [("learning", 1), ("experienced", 3)], ids=["learning", "experienced-3"])
def test_a_spreadsheet_program_lands_on_the_same_numbers_as_the_page(tmp_path: Path, units: str, wire_list: Path,
                                                                     crew: str, job_units: int) -> None:
    """The sample's counts pass a thousand, so the sentences' thousands separators are checked too. An experienced
    crew and a job of 3 units bring the crew pace and the units in the job into the formulas."""
    view = saved_view(wire_list=wire_list, crew=crew, job_units=job_units)
    source = tmp_path / "result.xlsx"
    source.write_bytes(export("xlsx", units=units, view=view))
    out = tmp_path / "out"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(source)],
                   check=True, capture_output=True, timeout=180)
    book = load_workbook(out / "result.xlsx", data_only=True)
    page = mathview.values(view["result"], "en", units, True)
    checked = 0
    for ws in book.worksheets:
        for row in ws.iter_rows(min_row=1, values_only=True):
            if len(row) > 6 and row[2] in page and isinstance(row[6], str) and row[6].startswith("= "):
                # The spreadsheet's own arithmetic gives the page's full-precision figure.
                assert row[3] == pytest.approx(page[row[2]], rel=1e-9, abs=1e-9), (ws.title, row[1])
                checked += 1
    assert checked > 60

    # The sentences are formulas too, and recalculated they read word for word as the typed version.
    layout = exports.pdf_report(view, "en", units, True)
    typed = {c.value for s in layout.sections for c in s.conditions}
    typed |= {line for s in layout.sections if s.answer for line in s.answer.lines}
    typed |= {c.detail for c in layout.cover} | {s.question for s in layout.sections}
    original = load_workbook(source)
    sentences = 0
    for ws in original.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("=") and ('"' in cell.value
                                                                                   or "FIXED(" in cell.value):
                    assert book[ws.title][cell.coordinate].value in typed, (ws.title, cell.coordinate)
                    sentences += 1
    assert sentences > 10
    summary = book["Summary"]
    assert summary["B7"].value == pytest.approx(page["limit_units"], rel=1e-12)
    assert summary["B10"].value == pytest.approx(page["unit_cost"], rel=1e-12)


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed here")
def test_the_limiting_area_sentence_follows_the_inputs(tmp_path: Path) -> None:
    """Three people in the Formboard area move the limit to Engineering; the sentences say so after a recalculation."""
    source = tmp_path / "result.xlsx"
    source.write_bytes(export("xlsx"))
    book = load_workbook(source)
    inputs = book["Inputs"]
    row = next(r for r in range(1, inputs.max_row + 1) if inputs.cell(r, 3).value == "people_a2")
    inputs.cell(row, 4).value = 3
    book.save(source)
    out = tmp_path / "out"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(source)],
                   check=True, capture_output=True, timeout=180)
    done = load_workbook(out / "result.xlsx", data_only=True)
    assert done["Summary"]["B7"].value == pytest.approx(31.140521603736868, rel=1e-12)
    assert done["Summary"]["D7"].value == "Limited by Engineering; 0.2 people needed there"
    assert done["Capacity"]["B23"].value == "Limited by Engineering: 0.2 people needed there for 4 units a week."


def test_the_inputs_sheet_marks_the_defaults_as_defaults() -> None:
    book = load_workbook(io.BytesIO(export("xlsx")))
    inputs = book["Inputs"]
    source = {inputs.cell(r, 3).value: inputs.cell(r, 6).value for r in range(5, inputs.max_row + 1)}
    assert source["people_a3"] == "Left blank: Defaults for a run"  # the Panel area took the default
    assert source["people_a1"] == "Typed on the Calculate screen" and source["demand"] == "Typed on the Calculate screen"


def test_the_pdf_math_breaks_lines_only_at_spaces(monkeypatch) -> None:
    """Every formula line wraps between words: no name or number is cut across two lines, and no closing bracket
    starts a line on its own."""
    from app import report_kit
    lines: list[tuple[float, str]] = []
    real = report_kit._Pdf.write

    def write(self, h, text, *args, **kwargs):
        before_y = self.get_y()
        out = real(self, h, text, *args, **kwargs)
        assert self.get_y() == before_y, f"a piece wrapped inside itself: {text!r}"
        lines.append((before_y, text))
        return out

    monkeypatch.setattr(report_kit._Pdf, "write", write)
    for lang in ("en", "es"):
        export("pdf", lang=lang, view=saved_view(wire_list=SAMPLE))
    starts = {}
    for y, text in lines:
        starts.setdefault(y, text)
    assert not [t for t in starts.values() if t.lstrip().startswith(")")]


def test_the_reports_name_the_crew_and_mark_engineering_once_per_job() -> None:
    view = saved_view(crew="experienced", job_units=3)
    text = pdf_text(export("pdf", view=view))
    assert "Experienced crew pace" in text and "Units in this job" in text and "(once per job)" in text
    assert "Minutes for the whole job, once" in " ".join(text.split())
    csv_text = export("csv", view=view).decode()
    assert "Terminal strip IDs (once per job)" in csv_text and "Fit and crimp (experienced crew, 33 %)" in csv_text
    es = pdf_text(export("pdf", lang="es", view=view))
    assert "Ritmo de la cuadrilla con experiencia" in es and "(una vez por trabajo)" in es
    hand = __import__("json").loads(export("json", view=view))
    assert hand["format_version"] == 2 and set(hand["order"]) == {"name", "quantity", "unit"}
    # Format 2 has a field for the job's engineering minutes, so they no longer ride in the flags.
    assert hand["capacity"]["engineering_minutes_per_job"] == view["result"]["engineering_job_minutes"]
    assert hand["capacity"]["engineering_minutes_per_job"] == pytest.approx(
        3 * sum(line["minutes"] for line in view["result"]["lines"] if line["stage"] == "engineering"))
    assert hand["capacity"]["units_in_job"] == 3
    assert not [f for f in hand["flags"] if f.startswith("Engineering is done once per job")]
    assert any(f.startswith("Experienced crew: ") and "33 %" in f for f in hand["flags"])


def _named(product: str = "Cabinet CC-7", description: str = "Pump skid") -> dict:
    view = saved_view()
    view["result"].update(product=product, description=description)
    return view


def test_every_report_names_the_panel_or_product_it_is_for() -> None:
    view = _named()
    text = " ".join(pdf_text(export("pdf", view=view)).split())
    assert "For: Cabinet CC-7 · Pump skid" in text
    assert "Example order 1 · Cabinet CC-7" in text  # each section's footer
    assert "Para: Cabinet CC-7 · Pump skid" in " ".join(pdf_text(export("pdf", lang="es", view=view)).split())
    rows = export("csv", view=view).decode().splitlines()
    assert rows[1] == "Panel or product,For: Cabinet CC-7 · Pump skid"
    book = load_workbook(io.BytesIO(export("xlsx", view=view)))
    assert book["Summary"]["A4"].value == "For: Cabinet CC-7 · Pump skid"
    assert book.worksheets[1]["A1"].value.endswith("· Example order 1 · Cabinet CC-7")
    assert exports.handoff({**view, "created_at": view["created_at"]}) == exports.handoff(saved_view())


def test_a_run_with_no_product_says_so() -> None:
    view = _named("", "")
    assert "The run names no panel or product" in " ".join(pdf_text(export("pdf", view=view)).split())
    book = load_workbook(io.BytesIO(export("xlsx", view=view)))
    assert book["Summary"]["A4"].value == "The run names no panel or product"
    assert book.worksheets[1]["A1"].value.endswith("· Example order 1")


def test_a_long_product_keeps_the_cover_and_footer_whole() -> None:
    from app import report_kit
    view = _named("P" * 120, "D " * 120)
    layout = exports.pdf_report(view, "en", "us", True)
    draw = report_kit._Draw(layout)
    label = draw.fit("Section 1 of 4 · Capacity · Example order 1 · " + "P" * 120)
    assert label.endswith("…")
    draw.pdf.set_font("Sans", "", 8)
    assert draw.pdf.get_string_width(label) <= draw.pdf.epw / 2
    text = pdf_text(export("pdf", view=view))
    assert text.count("What this report answers") == 1 and "Section 1 of 4" in text
    # The footer itself is cut with an ellipsis, not run past the page's middle.
    assert re.search(r"Example order 1 · P+…", text) and "P" * 120 not in text.replace("\n", "").split("Section 1")[1]


@pytest.mark.parametrize("lang,line,page", [("en", "Made by Manuel Campos for the manufacturing industry", "Page"),
                                            ("es", "Hecho por Manuel Campos para la industria manufacturera", "Página")])
def test_every_pdf_page_carries_the_short_author_line_within_its_half_of_the_footer(lang, line, page) -> None:
    """The footer says who made the app and for which industry, and nothing more: no font or icon licences (those stay
    in the README's credits). It fits its half of the footer, so up to page 100 it stays clear of the section label."""
    from app import report_kit
    body = export("pdf", lang=lang)
    text = pdf_text(body)
    pages = len(re.findall(rb"/Type\s*/Page\b", body))
    for n in range(1, pages + 1):
        assert f"{line} · {page} {n}" in text
    assert "By Manuel Campos" not in text and "Por Manuel Campos" not in text and "License" not in text
    draw = report_kit._Draw(exports.pdf_report(saved_view(), lang, "us", True))
    draw.pdf.set_font("Sans", "", 8)
    assert draw.pdf.get_string_width(draw.r.words.footer.format(n=100)) <= draw.pdf.epw / 2 - 2 * draw.pdf.c_margin



@pytest.mark.parametrize("parts,total", [((6.494, 0.494), 6.988), ((1.005, 2.004), 3.009), ((0.333, 0.333, 0.334), 1.0),
                                         ((88.6305, 78.70485, 57.659091), 224.994441)])
def test_parts_are_shown_so_they_add_up_to_the_total_as_shown(parts, total) -> None:
    """The cutting room's rule: each part is rounded, and the hundredths the rounded parts miss go to the parts whose
    rounding moved them furthest the other way, so a reader adding the parts lands on the total."""
    shown = [p for p, _ in exports.shown_parts(total, None, [(p, None) for p in parts])]
    assert round(sum(shown), 2) == mathview.rounded(total, 2)
    assert all(abs(s - p) < 0.0101 for s, p in zip(shown, parts))


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed here")
def test_the_cost_parts_add_up_in_the_report_and_the_recalculated_workbook(tmp_path: Path) -> None:
    view = saved_view()
    layout = exports.pdf_report(view, "en", "us", True)
    cost = next(s for s in layout.sections if s.key == "cost")
    labor, material = (float(m) for m in re.findall(r"\d+(?:\.\d+)?", cost.answer.lines[0].replace(",", "")))
    assert round(labor + material, 2) == float(cost.answer.value.replace(",", ""))
    source = tmp_path / "result.xlsx"
    source.write_bytes(export("xlsx", view=view))
    # The workbook writes the line and the chart's parts as formulas, not as the typed figures.
    typed = load_workbook(source)["Cost per unit"]
    cells = {(c.row, c.column): c.value for row in typed.iter_rows() for c in row}
    line_at = next(k for k, val in cells.items() if isinstance(val, str) and val.startswith('="Labor '))
    parts_at = [(r_, c_ + 2) for (r_, c_), val in cells.items() if val in ("Labor", "Material") and c_ == 2]
    assert line_at and len(parts_at) == 2
    assert all(str(cells[k]).startswith("=") for k in parts_at)
    out = tmp_path / "out"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(source)],
                   check=True, capture_output=True, timeout=180)
    book = load_workbook(out / "result.xlsx", data_only=True)
    sheet = book["Cost per unit"]
    lines = [c.value for row in sheet.iter_rows() for c in row if isinstance(c.value, str)]
    assert cost.answer.lines[0] in lines
    # The chart's figures are the same parts, so they add up to the cost per unit as shown.
    chart = [round(sheet.cell(*k).value, 2) for k in parts_at]
    assert chart == [labor, material]
    assert round(sum(chart), 2) == float(cost.answer.value.replace(",", ""))


@pytest.mark.parametrize("labor,material", [(44.99888, 22.985), (6.494, 0.494), (1.005, 2.004), (10.004, 5.004),
                                            (2.005, 3.005), (0.335, 0.335), (12.0, 3.5)])
def test_the_math_shows_the_same_parts_as_the_answer(labor, material) -> None:
    """The math's last cost step lands on the parts the answer and reports show, by the same rule."""
    total = labor + material
    (ls, _), (ms, _) = exports.shown_parts(total, None, [(labor, None), (material, None)])
    takes = mathview.taking_part(total, labor, material)
    cut = [mathview.rounded(labor, 2), mathview.rounded(material, 2)]
    if takes is not None:
        cut[takes] = round(mathview.rounded(total, 2) - cut[1 - takes], 2)
    assert cut == [ls, ms]


def test_the_cost_math_ends_on_the_parts_the_answer_shows() -> None:
    view = saved_view()
    layout = exports.pdf_report(view, "en", "us", True)
    cost = next(s for s in layout.sections if s.key == "cost")
    last = mathview.steps(view["result"], "en", "us", True)[-1]
    assert [f["code"] for f in last["formulas"]] == ["labor_shown", "material_shown", "cost_shown"]
    shown = [mathview.show_number(f["value"], 2) for f in last["formulas"][:2]]
    assert last["result"] == cost.answer.value
    assert cost.answer.lines[0] == f"Labor {float(shown[0]):.2f}; material {float(shown[1]):.2f}."


# ----- the final recheck (the owner's "Fix all four", Dec 24): thousands and percent columns as the page shows them --

def _big_view() -> dict:
    """The sample cabinet at 1,250 units a week with 1,500 people in the Formboard area: counts, conditions and inputs
    past a thousand (1,000 wire ends, 3,983 tie wraps, 2,383.8 ft of route)."""
    view = saved_view(wire_list=SAMPLE)
    s = seed_settings()
    s["method_by_product"]["value"]["standard"] = "formboard"
    r = calculate(parse_text(SAMPLE.read_text()), s, product_type="standard", demand=1250, plan_year=2027,
                  labeling="customer_file", cutting="manual",
                  headcount={"Engineering": 1, "Formboard area": 1500, "Panel area": 1}, estimated_elevations=2)
    r["defaults_used"] = [{"key": "demand", "value": 1250, "unit": ""}]
    view["result"] = r
    return view


BARE_NUMBER = re.compile(r"(?:^=|&)\(([A-Za-z_]\w*)\)(?:&|$)")


@pytest.mark.parametrize("lang", ["en", "es"])
def test_every_number_in_the_workbook_shows_the_pages_thousands_separator(lang: str) -> None:
    """Every number cell of a thousand or more is formatted with the page's thousands separator ("1,250"), the plan
    year aside (the page writes it 2027); a cell that holds a bare figure by formula carries a number format, never
    General; and a sentence never joins a figure in as General would print it ("1250 units a week"): each figure in
    it goes through FIXED with the page's decimals."""
    view = _big_view()
    book = load_workbook(io.BytesIO(export("xlsx", lang=lang, view=view)))
    year = view["result"]["plan_year"]
    plain, general, joined = [], [], []
    for ws in book.worksheets:
        for row in ws.iter_rows():
            for c in row:
                where = (ws.title, c.coordinate)
                if c.data_type == "n" and isinstance(c.value, (int, float)) and abs(c.value) >= 1000 \
                        and c.value != year and "#,##0" not in c.number_format:
                    plain.append((*where, c.value, c.number_format))
                if isinstance(c.value, str) and c.value.startswith("=") and c.data_type == "f":
                    if '"' not in c.value and "FIXED(" not in c.value and c.number_format == "General":
                        general.append((*where, c.value))
                    elif BARE_NUMBER.search(c.value) and '"' in c.value:
                        joined.append((*where, c.value[:80]))
    assert plain == [] and general == [] and joined == []
    inputs = book["Entradas" if lang == "es" else "Inputs"]
    shown = {inputs.cell(r, 3).value: (inputs.cell(r, 4).value, inputs.cell(r, 4).number_format)
             for r in range(5, inputs.max_row + 1)}
    assert shown["demand"] == (1250, "#,##0") and shown["people_a2"] == (1500, "#,##0")
    assert shown["drv_cable_ft"] == (2383.8, "#,##0.0") and shown["drv_ties"] == (3983, "#,##0")
    # The values stay the numbers themselves; a value under a thousand keeps the decimals it is shown with.
    assert shown["mpo_l1"] == (0.45, "#,##0.00") and shown["allowance"] == (15, "#,##0")


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed here")
@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_workbooks_conditions_read_the_thousands_as_the_page_does(tmp_path: Path, lang: str) -> None:
    """Recalculated by a spreadsheet program, the conditions read "1,250 units a week" and "1,500", word for word
    as the PDF prints them, and every sentence still reads as its typed version."""
    view = _big_view()
    source = tmp_path / "result.xlsx"
    source.write_bytes(export("xlsx", lang=lang, view=view))
    out = tmp_path / "out"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(source)],
                   check=True, capture_output=True, timeout=180)
    done = load_workbook(out / "result.xlsx", data_only=True)
    layout = exports.pdf_report(view, lang, "us", True)
    original = load_workbook(source)
    for section in layout.sections:
        ws, typed_ws = done[section.title[:31]], original[section.title[:31]]
        conditions = {ws.cell(r, 2).value: (ws.cell(r, 3).value, typed_ws.cell(r, 3).number_format)
                      for r in range(7, 7 + len(section.conditions))}
        for cond in section.conditions:
            if cond.value == str(view["result"]["plan_year"]):
                continue  # the page writes the year as 2027
            value, fmt = conditions[cond.label]
            if isinstance(value, (int, float)):  # a bare figure, shown by its format
                places = len(cond.value.split(".")[1]) if "." in cond.value else 0
                assert fmt == "#,##0" + ("." + "0" * places if places else ""), (section.key, cond.label)
                assert f"{value:,.{places}f}" == cond.value, (section.key, cond.label)
            else:
                assert value == cond.value, (section.key, cond.label)
    demand = "1,250 unidades por semana" if lang == "es" else "1,250 units a week"
    assert demand in {c.value for s in layout.sections for c in s.conditions}


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_percent_columns_read_as_the_page_shows_them(lang: str) -> None:
    """The page's ramp-up and material tables title their columns "Efficiency" and "Waste" and put "%" beside each
    number ("17.00 %", "10 %"); the CSV, the workbook and the PDF do the same. The workbook's cells stay numbers,
    the "%" in their format; the CSV's cells keep full precision."""
    import json
    words = json.loads((Path(__file__).resolve().parents[2] / "frontend" / "src" / "locales" / f"{lang}.json")
                       .read_text())["result"]["col"]
    view = _big_view()
    rows = list(csv.reader(io.StringIO(export("csv", lang=lang, view=view).decode("utf-8-sig"))))
    ramp_head = next(i for i, row in enumerate(rows) if row[:1] == [words["week"]])
    material_head = next(i for i, row in enumerate(rows) if words["waste"] in row or f'{words["waste"]} %' in row)
    assert rows[ramp_head][1] == words["efficiency"]
    waste_at = rows[material_head].index(words["waste"])
    ramp = rows[ramp_head + 1:ramp_head + 1 + len(view["result"]["ramp"])]
    assert [row[1] for row in ramp] == [f'{exports._g(w["efficiency"] * 100)} %' for w in view["result"]["ramp"]]
    material = rows[material_head + 1:material_head + 1 + len(view["result"]["material"])]
    assert [row[waste_at] for row in material] == [f'{exports._g(m.get("waste_percent", 0))} %'
                                                   for m in view["result"]["material"]]

    book = load_workbook(io.BytesIO(export("xlsx", lang=lang, view=view)))
    sheets = exports.SHEETS[lang]
    ramp_ws, material_ws = book[sheets["ramp"]], book[sheets["material"]]
    assert ramp_ws.cell(1, 2).value == words["efficiency"]
    assert [ramp_ws.cell(r, 2).number_format for r in range(2, ramp_ws.max_row + 1)] == ['#,##0.00" %"'] * len(ramp)
    waste_col = [c.value for c in material_ws[1]].index(words["waste"]) + 1
    waste = [material_ws.cell(r, waste_col) for r in range(2, material_ws.max_row + 1)]
    assert all(isinstance(c.value, (int, float)) and c.number_format.endswith('" %"') for c in waste)
    assert {c.number_format for c in waste if c.value == 10} == {'#,##0" %"'}

    text = pdf_text(export("pdf", lang=lang, view=view)).splitlines()
    assert f'{words["efficiency"]} %' not in text and words["efficiency"] in text
    assert "17.00 %" in text
    assert f'{words["waste"]} %' not in " ".join(text)
    # Each material row's own Waste cell, not a "10 %" anywhere (the conditions print one). In the appendix's
    # material table a row reads kind, item, per unit, unit, per week, waste, source, ..., so a row's waste is the
    # line just before its source cell.
    table = next(t for t in exports.tables(view, "us", lang, True) if t.sheet == exports.SHEETS[lang]["material"])
    at = next(i for i, line in enumerate(text) if line == table.title and text[i + 1] == table.columns[0])
    waste_cells = []
    for row in table.rows:
        at = next(j for j in range(at + 1, len(text)) if text[j] == exports._text(row[6]))
        waste_cells.append(text[at - 1])
    assert waste_cells == [f'{exports._g(m.get("waste_percent", 0))} %' for m in view["result"]["material"]]


@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("costs", [True, False])
def test_the_pdf_material_table_breaks_no_word(lang: str, costs: bool) -> None:
    """The PDF's material table wraps a cell only between words: its headers ("Desperdicio", "Unidad"), its kinds
    ("Consumable") and its numbers ("2,103,062.50") read whole on one line, not "Desper" / "dicio", "Unida" / "d",
    "Consumabl" / "e" or "2,103,062.5" / "0"."""
    view = _big_view()
    text = pdf_text(export("pdf", lang=lang, costs=costs, view=view)).splitlines()
    tables = exports.tables(view, "us", lang, costs)
    n = next(k for k, t in enumerate(tables) if t.sheet == exports.SHEETS[lang]["material"])
    table, after = tables[n], tables[n + 1]
    start = next(i for i, line in enumerate(text) if line == table.title and text[i + 1] == table.columns[0])
    end = next(i for i in range(start + 1, len(text)) if text[i] == after.title)
    shown = {word for line in text[start + 1:end] for word in line.split()}
    cells = list(table.columns) + [exports._text(c) for row in table.rows for c in row]
    broken = [word for cell in cells for word in cell.split() if word not in shown]
    assert broken == []


@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("units", ["us", "metric"])
@pytest.mark.parametrize("costs", [True, False])
def test_no_pdf_table_breaks_a_word(lang: str, units: str, costs: bool) -> None:
    """Every table of the PDF's appendix, the work lines (labor) included, wraps a cell only between words: a number
    ("1,603.1575", "11,144.365808") and a heading word ("Personas", "Conteo", "person-week") read whole on one
    line, never "1,603.15" / "75" or "Perso" / "nas"."""
    view = _big_view()
    shown_view = view if costs else strip_costs(copy.deepcopy(view))
    text = pdf_text(export("pdf", lang=lang, units=units, costs=costs, view=view)).splitlines()
    found = exports.tables(shown_view, units, lang, costs)
    at = text.index(exports.WORDS[lang]["appendix"])
    starts = []
    for table in found:
        at = text.index(table.title, at + 1)
        starts.append(at)
    broken = {}
    for n, table in enumerate(found):
        end = starts[n + 1] if n + 1 < len(found) else len(text)
        shown = {word for line in text[starts[n] + 1:end] for word in line.split()}
        cells = list(table.columns) + [exports._text(c) for row in table.rows for c in row]
        words = sorted({word for cell in cells for word in cell.split() if word not in shown})
        if words:
            broken[table.title] = words
    assert broken == {}


BARE_THOUSAND = re.compile(r"(?<![\d.,])\d{4,}(?![\d-])")


@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("units", ["us", "metric"])
@pytest.mark.parametrize("costs", [True, False])
def test_the_math_numbers_lines_print_the_thousands_as_the_screen_does(lang: str, units: str, costs: bool) -> None:
    """The math's numbers lines ("= ((1,500) × (46)) = 69,000") and each step's result ("= 1,164.95 min") print every
    number of 1,000 or more with the page's thousands separator, on the screen (the math the page receives), in the
    PDF and in the workbook's Numbers column, each workbook line word for word the screen's. The values do not change:
    the workbook's live formulas keep their plain constants. US and metric, with and without costs."""
    view = _big_view()
    shown_view = view if costs else strip_costs(copy.deepcopy(view))
    screen = mathview.steps(shown_view["result"], lang, units, costs)
    lines = {f["code"]: mathview.as_text(f["values"]) for s in screen for f in s["formulas"]}
    shown = [s["result"] for s in screen] + list(lines.values())
    assert [t for t in shown if BARE_THOUSAND.search(t)] == []
    assert "1,500" in " ".join(lines.values()) and "1,164.95 min" in [s["result"] for s in screen]

    year = str(view["result"]["plan_year"])
    text = pdf_text(export("pdf", lang=lang, units=units, costs=costs, view=view)).splitlines()
    assert [line for line in text if any(m != year for m in BARE_THOUSAND.findall(line))] == []
    drawn = {word for line in text for word in line.split()}
    numbers = {n for t in shown for n in re.findall(r"\d[\d,.]*\d|\d", t)}
    assert sorted(numbers - drawn) == []

    book = load_workbook(io.BytesIO(export("xlsx", lang=lang, units=units, costs=costs, view=view)))
    written = {}
    for ws in book.worksheets:
        for row in ws.iter_rows(min_col=3, max_col=7):
            code, numbers_cell = row[0].value, row[4].value
            if code in lines and isinstance(numbers_cell, str):
                written[code] = numbers_cell
    assert written == lines


def _shape(value):
    """A JSON value's shape: each key with its own shape, a list by its first item's, a number as a number."""
    if isinstance(value, dict):
        return {k: _shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_shape(value[0])] if value else []
    if isinstance(value, bool) or value is None:
        return type(value).__name__
    return "number" if isinstance(value, (int, float)) else type(value).__name__


def test_the_example_hand_off_file_has_the_exporters_shape_and_no_rate_or_cost() -> None:
    example = json.loads((EXAMPLE.parent / "example-handoff.json").read_text())
    made = json.loads(export("json"))
    assert _shape(example) == _shape(made)
    assert (example["format_version"], example["conventions_version"]) == (2, "1.4")
    assert set(example["capacity"]) == {"unit", "units_per_week", "limiting_area", "limiting_area_people",
                                        "limiting_area_people_needed", "target_efficiency_percent", "areas",
                                        "engineering_minutes_per_job", "units_in_job"}
    # The example is the worked example's run: its capacity answer is the result's, as the exporter writes it.
    assert example["capacity"] == made["capacity"]

    def keys(v):
        if isinstance(v, dict):
            return set(v) | set().union(*(keys(x) for x in v.values()))
        return set().union(set(), *(keys(x) for x in v)) if isinstance(v, list) else set()
    assert not {k for k in keys(example) | keys(made) if "rate" in k or "cost" in k or "price" in k}
