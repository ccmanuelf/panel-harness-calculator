"""The reports say what the screen says (the owner's rule, Dec 24): through the real server, a run's CSV, workbook and
PDF print every value, name and label the page's result shows (ResultDetails, its list of defaults, its full tables
and its list of settings that differ) in the page's words, in English and in Spanish. The words each check expects
are the page's: its locale files and lib/settingValueWords.ts, read where this file names them."""

import csv
import http.client
import json
from io import BytesIO, StringIO
from pathlib import Path

from openpyxl import load_workbook
from pdftext import pdf_text

from app.settings_store import seed_settings

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"
NO_GAUGE = "TB1,5,FERR-18,K1,A3,FERR-18,,BLU,1,2,0,G1,,\n"  # a row the count leaves out: "ignored: no gauge"


def call(server, method, path, body=None):
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=60)
    try:
        conn.request(method, path, body=None if body is None else json.dumps(body),
                     headers={"content-type": "application/json"})
        response = conn.getresponse()
        data = response.read()
        kind = response.getheader("content-type", "")
        return response.status, (json.loads(data) if kind.startswith("application/json") and data else data)
    finally:
        conn.close()


def save(server, changes: dict) -> None:
    status, _ = call(server, "PUT", "/api/settings", {"changes": {k: {"value": v} for k, v in changes.items()},
                                                     "note": ""})
    assert status == 200


def run(server, **fields) -> dict:
    """A saved run of the example list, every field left blank unless given, as a person leaves them on the page."""
    body = {"name": "Screen words", "length_unit": "ft", "headcount": {},
            "wire_list": {"format": "text", "content": EXAMPLE.read_text(), "filename": "example-wire-list.csv"}}
    status, view = call(server, "POST", "/api/runs", body | fields)
    assert status == 201, view
    return view


def exports(server, result_id: int, lang: str) -> dict:
    """The run's CSV rows, its workbook and its PDF's lines, in one language."""
    out = {}
    for kind in ("csv", "xlsx", "pdf"):
        status, body = call(server, "GET", f"/api/results/{result_id}/export/{kind}?lang={lang}")
        assert status == 200, (kind, lang)
        out[kind] = body
    return {"csv": list(csv.reader(StringIO(out["csv"].decode("utf-8-sig")))),
            "xlsx": load_workbook(BytesIO(out["xlsx"])), "pdf": pdf_text(out["pdf"]).splitlines()}


def table(rows: list[list[str]], title: str) -> list[list[str]]:
    """A CSV table by its title: its column row, then its rows."""
    start = rows.index([title]) + 1
    end = next((i for i in range(start, len(rows)) if not rows[i]), len(rows))
    return rows[start:end]


def sheet_rows(book, name: str) -> list[tuple[str, ...]]:
    return [tuple("" if c is None else str(c) for c in row) for row in book[name].iter_rows(values_only=True)]


def pdf_rows(lines: list[str]) -> str:
    """The PDF's lines as one text, so a table cell the page wraps ("Hours per headcount week ›" / "Engineering")
    reads whole: a row of the settings that differ reads "path default used"."""
    return " ".join(lines)


def pdf_pairs(lines: list[str]) -> list[tuple[str, str]]:
    """The PDF's label and value lines, as the conditions and the list of defaults draw them."""
    return [(lines[i].rstrip(": ").strip(), lines[i + 1]) for i in range(len(lines) - 1)]


# ----- the two faults the owner's recheck found ---------------------------------------------------------------------

def test_a_method_not_set_and_a_renamed_product_type_read_in_the_exports_as_on_the_screen(server):
    """The owner's recheck (Dec 24, "Fix all three"): a method no one set printed blank in the reports' list of
    settings that differ where the page's list says "not set" ("sin fijar"), and a product type renamed after the run
    kept its shipped name in a report's row where the page shows the name the settings hold now. Both read as on the
    screen now, in the CSV, the workbook and the PDF, in English and in Spanish."""
    methods = {k: "formboard" for k in seed_settings()["product_types"]["value"]} | {"back": None}
    hours = {"Engineering": 40, "Formboard area": None, "Panel area": None}
    save(server, {"method_by_product": methods, "hours_per_week": hours})
    view = run(server)  # the product type left blank takes the run default, standard ("Standard panel")
    assert view["result"]["product_type_name"] == "Standard panel"
    types = seed_settings()["product_types"]["value"] | {"standard": "Main cabinet"}
    save(server, {"product_types": types})  # renamed after the run, as a configurator may

    # The page's list (ResultDetails): the path's keys as plain words in English, a product type by its name now in
    # Spanish (productTypes), an area or a method by its Spanish; a value not set reads settings.notSet.
    expected = {
        "en": [("Hours per headcount week › Engineering", "not set", "40"),
               ("Method per product type › Standard", "not set", "Formboard"),
               ("Method per product type › Swing door", "not set", "Formboard"),
               ("Method per product type › Side", "not set", "Formboard"),
               ("Method per product type › Other", "not set", "Formboard")],
        "es": [("Horas por persona a la semana › Ingeniería", "sin fijar", "40"),
               ("Método por tipo de producto › Main cabinet", "sin fijar", "Arnés en formboard"),
               ("Método por tipo de producto › Puerta abatible", "sin fijar", "Arnés en formboard"),
               ("Método por tipo de producto › Panel lateral", "sin fijar", "Arnés en formboard"),
               ("Método por tipo de producto › Otro", "sin fijar", "Arnés en formboard")],
    }
    changed = {"en": ("Settings that differ from the defaults", "Settings changed"),
               "es": ("Ajustes distintos de los valores por defecto", "Ajustes cambiados")}
    product = {"en": ("Product type", "Standard panel"), "es": ("Tipo de producto", "Tablero estándar")}
    try:
        for lang in ("en", "es"):
            out = exports(server, view["id"], lang)
            title, sheet = changed[lang]
            assert sorted(tuple(r[:3]) for r in table(out["csv"], title)[1:]) == sorted(expected[lang]), lang
            assert sorted(r[:3] for r in sheet_rows(out["xlsx"], sheet)[1:]) == sorted(expected[lang]), lang
            text = pdf_rows(out["pdf"])
            for path, before, after in expected[lang]:
                assert f"{path} {before} {after}" in text, (lang, path)
            # The run's product type by its name now, as the page's result and its list of defaults show it.
            label, shipped = product[lang]
            pairs = pdf_pairs(out["pdf"])
            assert pairs.count((label, "Main cabinet")) == 2, lang  # the capacity condition and the default
            assert shipped not in text, lang
            summary = sheet_rows(out["xlsx"], out["xlsx"].sheetnames[0])
            assert (label, "Main cabinet") in [r[:2] for r in summary], lang
            capacity = sheet_rows(out["xlsx"], out["xlsx"].sheetnames[1])
            assert (label, "Main cabinet") in [r[1:3] for r in capacity], lang
        # The hand-off file stays as it was: English, its keys and the run's own words.
        status, handoff = call(server, "GET", f"/api/results/{view['id']}/export/json?lang=es")
        assert status == 200 and "Default used: product_type = standard" in handoff["flags"]
        assert "Main cabinet" not in json.dumps(handoff) and "sin fijar" not in json.dumps(handoff)
    finally:
        save(server, {"product_types": seed_settings()["product_types"]["value"],
                      "hours_per_week": seed_settings()["hours_per_week"]["value"]})


# ----- the same kind of mismatch across every row ------------------------------------------------------------------

def test_every_value_and_label_the_screen_shows_reads_the_same_in_the_exports(server):
    """A run with the legacy rules on, no people per area by default, the slow ramp-up and a hand-written label file,
    over a list with a row the count leaves out: every name, label and value the page's result shows reads in the
    exports in the page's words: the full tables' titles and columns, a count's name ("Jobs per unit"), a missing
    number ("—"), a number as the page shows it ("45", not "45.0"), the ignored row, the legacy rules' items, the
    methods, the curve and the rules by the page's words, the list of defaults, and true, false and a value not set
    in the list of settings that differ."""
    methods = {k: "formboard" for k in seed_settings()["product_types"]["value"]}
    defaults = seed_settings()["run_defaults"]["value"] | {"headcount": None}
    save(server, {"method_by_product": methods, "ramp_curve": "slow", "run_defaults": defaults})
    body = {"labeling": "hand_file",
            "wire_list": {"format": "text", "content": EXAMPLE.read_text() + NO_GAUGE, "filename": "list.csv"}}
    view = run(server, **body)
    r = view["result"]
    assert r["mode"] == "corrected" and r["ignored_rows"] and all(a["headcount"] is None for a in r["areas"])
    no_gauge = next(g["row"] for g in r["ignored_rows"] if g["reason"] == "no gauge")
    legacy = run(server, **body, overrides={"legacy": True})  # the legacy rules for this run only
    assert legacy["result"]["mode"] == "legacy"

    page = {
        "en": {"titles": ["Capacity by area", "Ramp-up", "Material per unit", "Work lines", "Counts from the wire list",
                          "Warnings", "Settings that differ from the defaults", "Where the legacy rules differ"],
               "areas": ["Area", "Minutes", "Hours per unit", "Hours per person-week", "People", "Units a week",
                         "Units an hour", "People needed", "Cost"],
               "lines": ["Stage", "Area", "Step", "Counted by", "Count", "Minutes each", "Minutes", "Source",
                         "Rate per hour", "Cost"],
               "job": "Jobs per unit", "ignored": "ignored: no gauge", "legacy_item": "driver: Sub-bundles",
               "changes": [("Ramp curve", "Linear", "Slow"), ("Defaults for a run › Headcount", "1", "not set")],
               "legacy_change": ("Legacy switch", "false", "true"),
               "conditions": [("Labeling method", "Hand-written file"), ("Rules", "legacy rules")],
               "curve": "slow start", "defaults": ("Filled with defaults", "Left blank, so the calculation used these"),
               "demand": ("Demand, units a week", "1 unit a week"), "people_format": "unit a week"},
        "es": {"titles": ["Capacidad por área", "Arranque", "Material por unidad", "Líneas de trabajo",
                          "Conteos de la lista de cables", "Advertencias", "Ajustes distintos de los valores por defecto",
                          "Dónde difieren las reglas anteriores"],
               "areas": ["Área", "Minutos", "Horas por unidad", "Horas por persona a la semana", "Personas",
                         "Unidades por semana", "Unidades por hora", "Personas necesarias", "Costo"],
               "lines": ["Etapa", "Área", "Paso", "Se cuenta por", "Conteo", "Minutos cada uno", "Minutos", "Fuente",
                         "Tarifa por hora", "Costo"],
               "job": "Trabajos por unidad", "ignored": "ignorada: sin calibre", "legacy_item": "conteo: Submazos",
               "changes": [("Curva de arranque", "Lineal", "Inicio lento"),
                           ("Valores por defecto para una corrida › Personas por área", "1", "sin fijar")],
               "legacy_change": ("Interruptor de reglas anteriores", "false", "true"),
               "conditions": [("Método de etiquetado", "Archivo hecho a mano"), ("Reglas", "reglas anteriores")],
               "curve": "inicio lento",
               "defaults": ("Con valores por defecto", "Quedaron en blanco, así que el cálculo usó estos"),
               "demand": ("Demanda, unidades por semana", "1 unidad por semana"), "people_format": "unidad por semana"},
    }
    try:
        for lang, want in page.items():
            out = exports(server, view["id"], lang)
            rows = out["csv"]
            # The full tables: the page's titles, in the report's order, and its columns.
            titles = [row[0] for i, row in enumerate(rows) if len(row) == 1 and i and not rows[i - 1]]
            assert titles == want["titles"], lang
            areas = table(rows, want["titles"][0])
            assert areas[0] == want["areas"], lang
            assert {row[4] for row in areas[1:]} == {"—"} and {row[5] for row in areas[1:]} == {"—"}, lang
            lines = table(rows, want["titles"][3])
            assert lines[0] == want["lines"], lang
            assert want["job"] in [row[3] for row in lines[1:]], lang
            counts = table(rows, want["titles"][4])
            assert want["job"] in [row[0] for row in counts[1:]], lang
            warnings = table(rows, want["titles"][5])
            assert [str(no_gauge), want["ignored"]] in warnings, lang
            items = table(rows, want["titles"][7])  # what the legacy rules would give, beside the corrected
            assert want["legacy_item"] in [row[0] for row in items[1:]], lang
            changes = [tuple(row[:3]) for row in table(rows, want["titles"][6])[1:]]
            assert set(want["changes"]) <= set(changes), (lang, changes)

            # The workbook: the same tables, a missing number as the page shows it, a number with no trailing zero.
            book = out["xlsx"]
            sheet = book.sheetnames[book.sheetnames.index("Áreas" if lang == "es" else "Areas")]
            cells = sheet_rows(book, sheet)
            assert list(cells[0]) == want["areas"] and {c[4] for c in cells[1:]} == {"—"}, lang
            assert {book[sheet].cell(r, 4).number_format for r in range(2, len(cells) + 1)} == {"General"}, lang
            assert set(want["changes"]) <= {c[:3] for c in sheet_rows(book, "Ajustes cambiados" if lang == "es" else "Settings changed")}, lang
            summary = book[book.sheetnames[0]]
            found = {summary.cell(r, 1).value: summary.cell(r, 2) for r in range(1, summary.max_row + 1)}
            assert want["defaults"][0] in found and want["defaults"][1] in found, lang
            demand = found[want["demand"][0]]
            assert demand.value == 1 and want["people_format"] in demand.number_format, lang

            # The PDF: the conditions, the curve, the list of defaults and the tables in the page's words.
            text = out["pdf"]
            pairs = pdf_pairs(text)
            assert want["conditions"][0] in pairs, lang
            assert any(want["curve"] in line for line in text), lang
            at = text.index(want["defaults"][0])
            assert text[at + 1] == want["defaults"][1], lang
            assert want["demand"] in pairs, lang
            for title in want["titles"]:
                assert title in text, (lang, title)
            assert "—" in text and want["ignored"] in text, lang
            hours = areas[1][3]  # the plan year's legal maximum, a whole number of hours
            assert hours in text and f"{hours}.0" not in text, lang  # as the page shows it
            whole = pdf_rows(text)
            for path, before, after in want["changes"]:
                assert f"{path} {before} {after}" in whole, (lang, path)

            # The legacy run: its rules by the page's words, true and false as the page shows them.
            out = exports(server, legacy["id"], lang)
            rows = out["csv"]
            change = want["legacy_change"]
            assert change in [tuple(row[:3]) for row in table(rows, want["titles"][6])[1:]], lang
            assert change in {c[:3] for c in sheet_rows(out["xlsx"], "Ajustes cambiados" if lang == "es" else "Settings changed")}, lang
            assert want["conditions"][1] in pdf_pairs(out["pdf"]), lang
            assert " ".join(change) in pdf_rows(out["pdf"]), lang
            assert "45" in out["pdf"] and "45.0" not in out["pdf"], lang  # the legacy sheets' 45 hours
    finally:
        save(server, {"ramp_curve": "linear", "run_defaults": seed_settings()["run_defaults"]["value"]})


def test_the_reports_words_are_the_pages():
    """Every word the reports take from the page is the page's own: its locale files, its mark for a missing number
    (lib/units.ts) and its count names (lib/names.ts), so a change on either side fails here until both agree."""
    import re

    from app import exports
    front = Path(__file__).resolve().parents[2] / "frontend" / "src"
    for lang in ("en", "es"):
        loc = json.loads((front / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
        page = exports.PAGE[lang]
        plural = lambda text: tuple(text.split(" | "))  # noqa: E731
        assert page["not_set"] == loc["settings"]["notSet"]
        assert page["methods"] == loc["run"]["methods"]
        assert page["curves"] == loc["result"]["curve"] and page["modes"] == loc["result"]["mode"]
        assert (page["defaults_title"], page["defaults_lead"]) == (loc["defaults"]["title"], loc["defaults"]["lead"])
        assert page["people_assigned"] == plural(loc["defaults"]["assigned"])
        assert page["demand_label"] == loc["run"]["demand"] and page["demand"] == plural(loc["answer"]["demand"])
        assert (page["row"], page["rows"], page["ignored"]) == (loc["result"]["row"], loc["result"]["rows"],
                                                                loc["result"]["ignored"])
        assert page["titles"] == {key: loc["result"][key] for key in page["titles"]}
        assert page["col"] == loc["result"]["col"]
        # The reports' own copies: the list of defaults' heading (its lead starts a line, so it takes a capital) and
        # a demand's words.
        x = exports.WORDS[lang]
        assert x["defaults"] == page["defaults_title"]
        assert x["defaults_lead"] == page["defaults_lead"][:1].upper() + page["defaults_lead"][1:]
        assert (x["demand_one"], x["demand_value"]) == tuple(w.replace("{n}", "{v}") for w in page["demand"])
        # A workbook's sheet names are unique and no longer than a sheet name may be.
        names = list(exports.SHEETS[lang].values())
        assert len(set(names)) == len(names) and all(len(n) <= 31 for n in names)
    units = (front / "lib" / "units.ts").read_text(encoding="utf-8")
    assert units.count("return '—'") == 2 and exports.PAGE["en"]["missing"] == exports.PAGE["es"]["missing"] == "—"
    names = (front / "lib" / "names.ts").read_text(encoding="utf-8")
    block = names.split("const DRIVERS: Record<string, [string, string]> = {", 1)[1].split("\n}", 1)[0]
    drivers = {k: (en, es) for k, en, es in re.findall(r"'(\w+)': \[\s*'([^']*)',\s*'([^']*)'\s*\]", block)}
    assert len(drivers) == 12
    assert {k: (exports.PAGE_DRIVERS["en"][k], exports.PAGE_DRIVERS["es"][k]) for k in drivers} == drivers
