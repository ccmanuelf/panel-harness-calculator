"""Spanish everywhere the backend writes: every refusal, the warnings, count notes and legacy rules a result carries,
and the settings' names, units and notes, which the page reads from its locale files. English comes back unchanged for
every message the sweep below finds; a name a configurator or the wire list wrote stays as written."""

import ast
import http.client
import json
import re
from pathlib import Path

import pytest

from app import mathview, words
from app.settings_store import seed_settings

APP = Path(__file__).resolve().parents[1] / "app"
LOCALES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "locales"
PAGE_WORDS = Path(__file__).resolve().parents[2] / "frontend" / "tests" / "fixtures" / "setting-value-words-es.json"
EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"


# ----- every message the backend writes has its Spanish -----------------------------------------------------------

# What each hole in a message holds, by the code that fills it: a plausible value, as the engine would write it.
HOLES = {
    "wait": "3", "row": "4", "item['row']": "4", "item['to_row']": "9", "column": "Qty", "item['reason']": "no gauge",
    "group": "TB1+K1", "method": "formboard", "spacing": "3", "step['name']": "Wiring", "line['step']": "Rack prep",
    "names.get(product_type, product_type)": "Back panel", "names[product_type]": "Back panel",
    "', '.join(unknown)": "x_step", "b": "prep_pack", "gauge": "18", "code": "FERR-18",
    "exc": "Wire waste for this product type is not set.", "a['area']": "Panel area",
    "current[key]['name']": "Ramp weeks", "settings[key]['name']": "Ramp weeks", "settings[m]['name']": "Ramp weeks",
    "problem": "the new value is not the same kind as the old", "MAX_ROWS": "20000",
    "name": "Ramp weeks", "low": "1", "high": "52", "most": "500", "rest": "1,234", "MAX_LINES": "100,000",
}
# Holes the engine quotes with repr(): a value the person or a setting gave, copied as it is.
QUOTED = {"key", "change.source", "text.strip()", "length_unit", "curve", "crew", "stage", "driver", "product_type",
          "labeling", "cutting"}


def _sample(node: ast.expr) -> str:
    """A message as it reads with plausible values in its holes."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else ""
    if isinstance(node, ast.IfExp):  # a catalog's own name, else the engine's words
        return _sample(node.body) or _sample(node.orelse)
    if isinstance(node, ast.BinOp):
        left = _sample(node.left)
        if isinstance(node.right, ast.Call) or isinstance(node.left, ast.Call):  # ", ".join(names)
            joined = "Gauge, Qty" if "column" in left else "Allowance (PF&D), Target efficiency"
            return left + joined if isinstance(node.right, ast.Call) else joined + _sample(node.right)
        return left + _sample(node.right)
    if not isinstance(node, ast.JoinedStr):
        return ""
    out = ""
    for part in node.values:
        if isinstance(part, ast.Constant):
            out += part.value
            continue
        code = ast.unparse(part.value)
        if part.conversion == ord("r") or code in QUOTED and part.conversion != -1:
            out += repr("x_value")
        elif code == "key":  # "driver: {key}" in the legacy differences
            out += "sub_bundles"
        elif code == "MAX_ROWS":
            out += f"{20000:,}"
        else:
            assert code in HOLES, f"a new hole in a message: {code}; add a plausible value to HOLES"
            out += HOLES[code]
    return out


def _driver_note(node: ast.Call) -> ast.expr | None:
    if len(node.args) >= 3:
        return node.args[2]
    return next((k.value for k in node.keywords if k.arg == "note"), None)


def messages() -> list[tuple[str, str]]:
    """Every text the backend raises, or writes into a result, as the source spells it."""
    found = []
    for path in sorted(APP.rglob("*.py")):
        if path.name == "words.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            texts: list[ast.expr] = []
            if isinstance(node, ast.Call) and node.args:
                name = ast.unparse(node.func)
                if name == "HTTPException":
                    texts.append(node.args[-1])
                elif name in ("MissingSetting", "WireListError"):
                    texts.append(node.args[0])
                elif name == "Driver" and _driver_note(node) is not None:
                    texts.append(_driver_note(node))
            if isinstance(node, ast.Dict) and path.parent.name == "engine":  # the reports' own words are elsewhere
                for key, value in zip(node.keys, node.values):
                    if isinstance(key, ast.Constant) and key.value in ("message", "rule", "reason", "item"):
                        texts.append(value)
                    elif isinstance(key, ast.Constant) and key.value in ("legacy", "corrected") and \
                            isinstance(value, ast.Constant) and isinstance(value.value, str):
                        texts.append(value)  # a legacy difference that is words, not a number
            if isinstance(node, ast.Assign) and path.parent.name == "engine" and ast.unparse(node.targets[0]) == "text":
                texts.append(node.value)  # a warning built before it is stored
            if isinstance(node, ast.Assign) and path.parent.name == "engine" and \
                    isinstance(node.targets[0], ast.Tuple) and isinstance(node.value, ast.Tuple):
                texts.extend(v for t, v in zip(node.targets[0].elts, node.value.elts, strict=True)
                             if ast.unparse(t) == "name")  # a material line's name, set with its unit and quantity
            if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "RULES":
                texts.extend(node.value.values)
            for text in texts:
                if isinstance(text, (ast.Name, ast.Subscript, ast.Attribute)) or (
                        isinstance(text, ast.Call) and ast.unparse(text) in ("str(exc)", "RULES.get(key, '')")):
                    continue  # a value passed on (a setting's own item name, an engine message checked where written)
                found.append((f"{path.relative_to(APP)}:{text.lineno}", _sample(text)))
    return [(where, text) for where, text in found if text]


def test_the_sweep_finds_the_messages():
    assert len(messages()) > 80


@pytest.mark.parametrize(("where", "text"), messages())
def test_every_message_has_its_spanish(where, text):
    # A material line's name goes through part_name, so a catalog's own name is never taken for a message.
    spanish = words.part_name(text, "es") if words.part_name(text, "es") != text else words.say(text, "es")
    assert spanish != text, f"{where}: no Spanish for {text!r}"
    assert words.say(text, "en") == text
    leftover = re.findall(r"\b(the|is|are|must|missing|than|and|or|set|not|per|Row|Rows|ignored|minutes)\b", spanish)
    assert not leftover, f"{where}: {spanish!r}"


def test_a_value_that_does_not_fit_a_setting_names_the_setting_and_area_in_spanish():
    assert words.say("Labor rate per area: Panel area: the new value is not the same kind as the old.", "es") == \
        "Tarifa de mano de obra por área: Área de panel: el valor nuevo no es del mismo tipo que el anterior."
    assert words.say("Ramp weeks: a number must be finite.", "es") == "Semanas de arranque: un número debe ser finito."


def test_names_inside_messages_read_in_spanish():
    assert words.say("Method per product type for Standard panel is not set.", "es") == \
        "Falta el método para el tipo de producto Tablero estándar."
    assert words.say("Wiring minutes for Back panel are not set.", "es") == \
        "Faltan los minutos de Cableado para Panel trasero."
    assert words.say("Ramp weeks is not set.", "es") == "Falta el valor de Semanas de arranque."
    assert words.say("Tie spacing for point_to_point is not set.", "es") == \
        "Falta el espaciado de cinchos para Cableado punto a punto."
    assert words.say("Shipped estimates in use, not measured values: Allowance (PF&D), Tie spacing.", "es") == \
        "Estimados de fábrica en uso, no valores medidos: Tolerancia (personal, fatiga y demora), Espaciado de cinchos."


def test_one_minute_reads_singular():
    assert words.say("Too many failed sign-ins for this username. Try again in 1 minutes.", "es").endswith(
        "en 1 minuto.")
    assert words.say("Too many failed sign-ins for this username. Try again in 12 minutes.", "es").endswith(
        "en 12 minutos.")


def test_unknown_text_and_names_a_person_wrote_come_back_unchanged():
    for text in ("Not Found", "Method Not Allowed", "Our crimp step: no driver 'x'", "Wire, 10 AWG", "TB1+K1", ""):
        assert words.say(text, "es") == text
    assert words.say("My own step minutes are not set.", "es") == "Faltan los minutos de My own step."
    assert words.say(None, "es") is None and words.say(4.5, "es") == 4.5


def test_a_result_view_is_translated_without_touching_the_saved_result():
    result = {"warnings": [{"row": None, "message": "No route length; counted as 0 ft."}],
              "ignored_rows": [{"row": 3, "reason": "no gauge"}],
              "drivers": {"job": {"value": 1, "source": "counted", "note": "once per job"}},
              "legacy_differences": [{"item": "quick ramp-up", "legacy": "uncapped", "corrected": "capped at target",
                                      "rule": "Quick ramp-up never exceeds target."},
                                     {"item": "total minutes", "legacy": 10.0, "corrected": 9.5,
                                      "rule": "The sum of the differences above."}],
              "material": [{"item": "Tie wrap, medium"}]}
    view = {"result": result, "differs_from_default": [{"name": "Ramp weeks", "value": 6}]}
    before = json.dumps(view, sort_keys=True)
    es = words.localize(view, "es")
    assert json.dumps(view, sort_keys=True) == before
    assert words.localize(view, "en") == view  # English: nothing to translate here
    r = es["result"]
    assert r["warnings"][0]["message"] == "Sin largo de ruta; se cuenta como 0 ft."
    assert r["ignored_rows"][0]["reason"] == "sin calibre"
    assert r["drivers"]["job"]["note"] == "una vez por trabajo"
    assert r["legacy_differences"][0] == {"item": "arranque rápido", "legacy": "sin tope",
                                          "corrected": "con tope en la meta",
                                          "rule": "El arranque rápido nunca pasa de la meta."}
    assert r["legacy_differences"][1]["legacy"] == 10.0
    assert r["material"][0]["item"] == "Cincho, mediano"  # a shipped catalog name, as the math view shows it
    assert es["differs_from_default"][0]["name"] == "Semanas de arranque"


# ----- the settings' words, the same on the page and in the backend ------------------------------------------------

def test_every_seeded_setting_has_its_spanish_name_unit_and_note():
    seed = seed_settings()
    assert set(words.SETTINGS) == set(seed)
    for key, entry in seed.items():
        name, unit, note = words.SETTINGS[key]
        assert name and words.say(entry["name"], "es") == name
        assert unit and bool(note) == bool(entry.get("note")), key
        if entry.get("note"):
            assert words.say(entry["note"], "es") == note


def test_the_page_shows_the_same_words_as_the_backend():
    en = json.loads((LOCALES / "en.json").read_text(encoding="utf-8"))["words"]
    es = json.loads((LOCALES / "es.json").read_text(encoding="utf-8"))["words"]
    seed = seed_settings()
    assert set(en["setting"]) == set(es["setting"]) == set(seed)
    for key, entry in seed.items():
        assert en["setting"][key] == {f: entry[f] for f in ("name", "unit", "note") if entry.get(f)}, key
        name, unit, note = words.SETTINGS[key]
        assert es["setting"][key] == {f: v for f, v in (("name", name), ("unit", unit), ("note", note)) if v}, key
    assert (en["versionNote"]["shipped"], es["versionNote"]["shipped"]) == words.SHIPPED_VERSION_NOTE
    page = {lang: json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("en", "es")}
    assert (page["en"]["run"]["nameHint"], page["es"]["run"]["nameHint"]) == words.UNTITLED
    for field, shipped in words.SAMPLE_WORDS.items():
        assert (page["en"]["sample"][field], page["es"]["sample"][field]) == shipped, field
    # The field names inside a setting's value: the reports' Spanish is the page's (lib/settingValueWords.ts).
    ts = (LOCALES.parent / "lib" / "settingValueWords.ts").read_text(encoding="utf-8")
    block = ts.split("const FIELDS_ES: Record<string, string> = {", 1)[1].split("}", 1)[0]
    assert dict(re.findall(r"^\s+(\w+): '([^']*)',$", block, flags=re.M)) == words.FIELDS
    # The shipped catalog's names: the Settings screen's Spanish is the answer's and the reports' (mathview).
    block = ts.split("const MATERIALS_ES: Record<string, string> = {", 1)[1].split("}", 1)[0]
    assert dict(re.findall(r"^\s+'([^']+)': '([^']*)',$", block, flags=re.M)) == mathview.MATERIALS_ES


def test_a_result_reads_its_blank_name_and_the_sample_words_in_the_language():
    assert words.result_text("", "name", "es") == "Corrida sin nombre"
    assert words.result_text("Untitled run", "name", "es") == "Corrida sin nombre"
    assert words.result_text("", "name", "en") == "Untitled run"
    assert words.result_text("Gabinete de control de muestra", "name", "en") == "Sample control cabinet"
    assert words.result_text("Sample control cabinet", "name", "es") == "Gabinete de control de muestra"
    assert words.result_text("Made-up product for the published sample cabinet", "description", "es") == \
        "Producto inventado para el gabinete de muestra publicado"
    assert words.result_text("Our cabinet", "name", "es") == "Our cabinet"  # typed: as typed
    assert words.result_text("Untitled run", "product", "es") == "Untitled run"  # the blank wording is the name's


# ----- through the app ---------------------------------------------------------------------------------------------

def call(server, method, path, body=None):
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=30)
    try:
        conn.request(method, path, body=None if body is None else json.dumps(body),
                     headers={"content-type": "application/json", "accept-language": "es-MX,es;q=0.9"})
        response = conn.getresponse()
        return response.status, json.loads(response.read() or b"null")
    finally:
        conn.close()


def run_body():
    return {"name": "Words", "product_type": "standard", "demand": 4, "plan_year": 2027,
            "headcount": {"Engineering": 1, "Formboard area": 1, "Panel area": 1}, "estimated_elevations": 2,
            "labeling": "customer_file", "cutting": "manual", "length_unit": "ft",
            "wire_list": {"format": "text", "content": EXAMPLE.read_text(), "filename": "example-wire-list.csv"}}


def test_a_refusal_comes_in_the_language_the_page_asks_for(server):
    english = "Method per product type for Standard panel is not set."
    # The browser's own Accept-Language never decides: only the page's ?lang= or its X-Page-Language header does, so
    # English stays as it was.
    assert call(server, "POST", "/api/preview", run_body()) == (422, {"detail": english})
    assert call(server, "POST", "/api/preview?lang=en", run_body()) == (422, {"detail": english})
    assert call(server, "POST", "/api/preview?lang=es", run_body()) == \
        (422, {"detail": "Falta el método para el tipo de producto Tablero estándar."})
    assert call(server, "GET", "/api/results/999?lang=es") == (404, {"detail": "No existe ese resultado."})
    assert call(server, "GET", "/api/nothing-here?lang=es") == (404, {"detail": "Not Found"})


def test_a_settings_save_refusal_reads_in_spanish(server):
    body = {"changes": {"ramp_weeks": {"value": "six"}}, "note": ""}
    assert call(server, "PUT", "/api/settings", body)[1]["detail"] == \
        "Ramp weeks: the new value is not the same kind as the old."
    assert call(server, "PUT", "/api/settings?lang=es", body)[1]["detail"] == \
        "Semanas de arranque: el valor nuevo no es del mismo tipo que el anterior."


def test_a_result_reads_in_spanish_and_stays_english_when_saved(server):
    methods = {k: "point_to_point" for k in seed_settings()["product_types"]["value"]}
    status, _ = call(server, "PUT", "/api/settings", {"changes": {"method_by_product": {"value": methods}}, "note": ""})
    assert status == 200
    status, view = call(server, "POST", "/api/runs?lang=es", run_body())
    assert status == 201
    messages = [w["message"] for w in view["result"]["warnings"]]
    assert any(m.startswith("Estimados de fábrica en uso, no valores medidos: ") for m in messages)
    assert not any("Shipped estimates" in m for m in messages)
    assert "Método por tipo de producto" in [d["name"] for d in view["differs_from_default"]]
    status, english = call(server, "GET", f"/api/results/{view['id']}")
    assert [words.say(d["rule"], "es") for d in english["result"]["legacy_differences"]] == \
        [d["rule"] for d in view["result"]["legacy_differences"]]
    assert any(w["message"].startswith("Shipped estimates in use") for w in english["result"]["warnings"])
    assert "Method per product type" in [d["name"] for d in english["differs_from_default"]]
    status, again = call(server, "GET", f"/api/results/{view['id']}?lang=es")
    assert again["result"]["warnings"] == view["result"]["warnings"]
    # The Spanish reports carry the same Spanish warnings; the hand-off file stays English for the programs that read it.
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=60)
    conn.request("GET", f"/api/results/{view['id']}/export/csv?lang=es")
    csv_text = conn.getresponse().read().decode()
    conn.close()
    assert "Estimados de fábrica en uso" in csv_text and "Shipped estimates" not in csv_text
    conn = http.client.HTTPConnection(host, port, timeout=60)
    conn.request("GET", f"/api/results/{view['id']}/export/json?lang=es")
    handoff = json.loads(conn.getresponse().read())
    conn.close()
    assert any(f.startswith("Shipped estimates in use") for f in handoff["flags"])


def _export(server, result_id: int, kind: str, lang: str) -> bytes:
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=60)
    try:
        conn.request("GET", f"/api/results/{result_id}/export/{kind}?lang={lang}")
        return conn.getresponse().read()
    finally:
        conn.close()


def test_every_shipped_catalog_name_and_unit_has_its_spanish():
    """The seed file's wire master, terminal lookup, tie-wrap parts and consumables: each name and unit reads in
    Spanish, save "ft", the same word in both; part codes, gauges and wire ranges are not names."""
    seed = seed_settings()
    names = {row.get("part") or row["item"] for key in ("wire_master", "terminal_lookup", "tie_wraps", "consumables")
             for row in seed[key]["value"]}
    units = {row["unit"] for key in ("wire_master", "terminal_lookup", "tie_wraps", "consumables")
             for row in seed[key]["value"]}
    assert len(names) == 18
    assert names == set(mathview.MATERIALS_ES)
    assert units - {"ft"} == set(mathview.MATERIAL_UNITS_ES)
    for spanish in mathview.MATERIALS_ES.values():  # the codes and gauges stay: "AWG", "#8"
        assert spanish not in names


def test_shipped_catalog_names_read_in_spanish_and_a_typed_name_stays_as_typed(server):
    """Through the app: the Spanish answer, its math and its reports name the shipped catalog's parts and units in
    Spanish; the English ones are unchanged; a name or unit that is not word for word a shipped one stays as typed in
    both languages."""
    methods = {k: "point_to_point" for k in seed_settings()["product_types"]["value"]}
    assert call(server, "PUT", "/api/settings", {"changes": {"method_by_product": {"value": methods}},
                                                 "note": ""})[0] == 200
    status, view = call(server, "POST", "/api/runs?lang=es", run_body())
    assert status == 201
    items = {m["item"]: m["unit"] for m in view["result"]["material"]}
    assert items["Cinta"] == "rollo" and items["Tarima"] == "pz" and items["Cincho, mediano"] == "pz"
    assert any(i.startswith("Cable, ") and i.endswith(" AWG") for i in items)
    assert not {"Tape", "Pallet", "Tie wrap, medium"} & set(items) and "roll" not in items.values()
    math = json.dumps(view["math"], ensure_ascii=False)
    assert "Precio por rollo, Cinta" in math and "Tape" not in math and not re.search(r"\broll\b", math)
    status, english = call(server, "GET", f"/api/results/{view['id']}")
    assert {m["item"]: m["unit"] for m in english["result"]["material"]}["Tape"] == "roll"
    assert "Price per roll, Tape" in json.dumps(english["math"])
    csv_es = _export(server, view["id"], "csv", "es").decode()
    assert "Cinta" in csv_es and "rollo" in csv_es and "Tape" not in csv_es and "Wire, 1" not in csv_es
    assert not re.search(r"\broll\b", csv_es)
    assert "Tape" in _export(server, view["id"], "csv", "en").decode()
    from io import BytesIO

    from openpyxl import load_workbook
    cells = {str(c.value) for ws in load_workbook(BytesIO(_export(server, view["id"], "xlsx", "es"))).worksheets
             for row in ws.iter_rows() for c in row if c.value is not None}
    assert any("Cinta" in c for c in cells) and not any("Tape" in c for c in cells)
    from pdftext import pdf_text
    pdf = pdf_text(_export(server, view["id"], "pdf", "es"))
    assert "Cinta" in pdf and "Tape" not in pdf and not re.search(r"\broll\b", pdf)
    # The hand-off file stays English for the programs that read it.
    handoff = json.loads(_export(server, view["id"], "json", "es"))
    assert {m["item"] for m in handoff["material_lines"]} >= {"Tape", "Pallet"}

    consumables = seed_settings()["consumables"]["value"]
    typed = [dict(consumables[0], item="Blue tape 2 in", unit="roll of 60 yd")] + consumables[1:]
    assert call(server, "PUT", "/api/settings", {"changes": {"consumables": {"value": typed}}, "note": ""})[0] == 200
    try:
        for lang in ("es", "en"):
            status, typed_view = call(server, "POST", f"/api/preview?lang={lang}", run_body())
            assert status == 200
            lines = {m["item"]: m["unit"] for m in typed_view["result"]["material"]}
            assert lines["Blue tape 2 in"] == "roll of 60 yd"
            assert ("Tarima" if lang == "es" else "Pallet") in lines
    finally:
        assert call(server, "PUT", "/api/settings", {"changes": {"consumables": {"value": consumables}},
                                                     "note": ""})[0] == 200


def test_the_reports_print_a_changed_value_as_the_page_prints_it():
    """Every text in the seed file, under the last key of its path, and every shipped word the page's rule knows (the
    source, curve, method, step, area, product type, stage, count and catalog words), with names someone typed: the
    reports' list of settings that differ prints the page's word for each, in Spanish and in English (frontend
    lib/settingValueWords.ts valueWord), and each key of an entry's path as the page's keyWord. The page's test writes
    those words into the fixture this test reads, so the two rules stay equal."""
    from app import exports
    page = json.loads((PAGE_WORDS).read_text(encoding="utf-8"))
    pairs = page["pairs"]
    assert len(pairs) > 2000 and len(page["pairs_en"]) == len(pairs)
    assert [[f, v, w] for f, v, w in pairs if exports.page_value_word(v, f) != w] == []
    assert [[f, v, w] for f, v, w in pairs if exports._word(v, "es", f) != w] == []
    assert [[f, v, w] for f, v, w in page["pairs_en"] if exports._word(v, "en", f) != w] == []
    assert len(page["keys"]) > 100
    assert [[k, es, en] for k, es, en in page["keys"]
            if (exports.key_word(k, "es"), exports.key_word(k, "en")) != (es, en)] == []
    for field, value, word in (("style", "stud", "Perno"), ("style", "barrel", "Barril"),
                               ("kind", "percent", "Porcentaje"), ("source", "table", "Tabla"), ("labeling", "customer_file", "Archivo del cliente"),
                               ("minutes", "labeling", "Minutos por método de etiquetado"), ("1", "crate", "Huacal"),
                               ("unit", "roll", "Rollo"), ("item", "Crate", "Crate")):
        assert [field, value, word] in pairs and exports._word(value, "es", field) == word


def _changed_rows(server, result_id: int, lang: str) -> dict[str, list[tuple[str, str, str]]]:
    """The "settings that differ" rows of a saved result's CSV, workbook and PDF in one language, as (path, default,
    used); the PDF as its drawn lines that name the consumables setting's changed entries."""
    import csv
    from io import BytesIO, StringIO

    from openpyxl import load_workbook
    from pdftext import pdf_text

    title = "Ajustes distintos de los valores por defecto" if lang == "es" else "Settings that differ from the defaults"
    lines = list(csv.reader(StringIO(_export(server, result_id, "csv", lang).decode("utf-8-sig"))))
    start = lines.index([title]) + 2
    end = next((i for i in range(start, len(lines)) if not lines[i]), len(lines))
    out = {"csv": [(r[0], r[1], r[2]) for r in lines[start:end]]}
    book = load_workbook(BytesIO(_export(server, result_id, "xlsx", lang)))
    sheet = book["Ajustes cambiados" if lang == "es" else "Settings changed"]
    out["xlsx"] = [tuple("" if c is None else str(c) for c in row[:3])
                   for row in sheet.iter_rows(min_row=2, values_only=True)]
    out["pdf"] = [(line, "", "") for line in pdf_text(_export(server, result_id, "pdf", lang)).splitlines()]
    return out


def test_a_renamed_shipped_material_reads_in_the_language_in_the_exports_changed_settings(server):
    """A shipped catalog name or unit that a configurator replaced: the Spanish CSV, workbook and PDF list its default
    in Spanish ("Cinta", "Rollo"), as the page's list does (ResultDetails, valueWord), and the typed value as the
    page prints it, even one that is word for word a step name ("Crate" stays "Crate", not "Huacal"; a lowercase word
    gets its capital, "box" → "Box"); the English exports print the English page's words ("Item", "Roll"); the
    hand-off file stays English."""
    methods = {k: "point_to_point" for k in seed_settings()["product_types"]["value"]}
    assert call(server, "PUT", "/api/settings", {"changes": {"method_by_product": {"value": methods}},
                                                 "note": ""})[0] == 200
    consumables = seed_settings()["consumables"]["value"]
    assert [c["item"] for c in consumables] == ["Tape", "ID tag", "Carton", "Pallet"]
    typed = [dict(consumables[0], item="Blue tape 2 in", unit="box"), consumables[1], consumables[2],
             dict(consumables[3], item="Crate")]
    assert call(server, "PUT", "/api/settings", {"changes": {"consumables": {"value": typed}}, "note": ""})[0] == 200
    try:
        status, view = call(server, "POST", "/api/runs?lang=es", run_body())
        assert status == 201
        spanish = _changed_rows(server, view["id"], "es")
        expected = {("Consumibles por unidad › 1 › Artículo", "Cinta", "Blue tape 2 in"),
                    ("Consumibles por unidad › 1 › Unidad", "Rollo", "Box"),
                    ("Consumibles por unidad › 4 › Artículo", "Tarima", "Crate")}
        for kind in ("csv", "xlsx"):
            assert expected <= set(spanish[kind]), kind
            text = json.dumps(spanish[kind], ensure_ascii=False)
            assert "Tape" not in text and "Pallet" not in text and "Huacal" not in text
            assert not re.search(r"\broll\b", text)
        pdf = "\n".join(line for line, _, _ in spanish["pdf"])
        assert "Cinta" in pdf and "Tarima" in pdf and "Blue tape 2 in" in pdf and "Crate" in pdf
        assert "Tape" not in pdf and "Pallet" not in pdf and "Huacal" not in pdf and not re.search(r"\broll\b", pdf)

        english = _changed_rows(server, view["id"], "en")
        expected = {("Consumables per unit › 1 › Item", "Tape", "Blue tape 2 in"),
                    ("Consumables per unit › 1 › Unit", "Roll", "Box"),
                    ("Consumables per unit › 4 › Item", "Pallet", "Crate")}
        for kind in ("csv", "xlsx"):
            assert expected <= set(english[kind]), kind
            text = json.dumps(english[kind])
            assert "Cinta" not in text and "Tarima" not in text and "rollo" not in text
        pdf = "\n".join(line for line, _, _ in english["pdf"])
        assert "Tape" in pdf and "Pallet" in pdf and "Cinta" not in pdf and "Tarima" not in pdf

        handoff = json.dumps(json.loads(_export(server, view["id"], "json", "es")), ensure_ascii=False)
        assert "Cinta" not in handoff and "Tarima" not in handoff and "rollo" not in handoff
    finally:
        assert call(server, "PUT", "/api/settings", {"changes": {"consumables": {"value": consumables}},
                                                     "note": ""})[0] == 200


def raw(server, method, path, body=None, lang=None):
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=30)
    headers = {"content-type": "application/json"} | ({"x-page-language": lang} if lang else {})
    try:
        conn.request(method, path, body=None if body is None else json.dumps(body), headers=headers)
        response = conn.getresponse()
        return response.status, response.getheader("x-problem"), json.loads(response.read() or b"null")
    finally:
        conn.close()


def test_a_run_stopped_for_its_method_says_so_by_a_code_in_either_language(server):
    """The page shows the method pick from the code, since the words come in the page's language."""
    unset = run_body() | {"overrides": {"method_by_product": {"standard": None, "back": None, "swing_door": None,
                                                          "side": None, "other": None}}}
    for lang in (None, "es"):
        status, problem, body = raw(server, "POST", "/api/preview", unset, lang)
        assert (status, problem) == (422, "method-not-set")
    assert body == {"detail": "Falta el método para el tipo de producto Tablero estándar."}
    status, problem, body = raw(server, "POST", "/api/preview", unset | {"labeling": "glue"}, "es")
    assert status == 422 and problem is None


def test_a_value_of_the_wrong_shape_names_its_field_with_the_check_in_spanish(server):
    """The framework's own field checks keep the field's key and say what is wrong in the page's language; English
    stays as the framework wrote it."""
    english = raw(server, "POST", "/api/preview", run_body() | {"product": "Cabinet\tCC-7", "job_units": 0})
    spanish = raw(server, "POST", "/api/preview", run_body() | {"product": "Cabinet\tCC-7", "job_units": 0}, "es")
    assert english[0] == spanish[0] == 422
    assert [(e["loc"], e["msg"]) for e in english[2]["detail"]] == [
        (["body", "product"], "String should match pattern '^[^\\x00-\\x1f\\x7f]*$'"),
        (["body", "job_units"], "Input should be greater than or equal to 1")]
    assert [(e["loc"], e["msg"]) for e in spanish[2]["detail"]] == [
        (["body", "product"], "tiene un carácter que no se admite aquí (como un tabulador o un salto de línea)"),
        (["body", "job_units"], "debe ser 1 o más")]
    long = raw(server, "POST", "/api/preview", run_body() | {"description": "x" * 241, "crew": "z"}, "es")[2]
    assert [e["msg"] for e in long["detail"]] == ["admite como máximo 240 caracteres",
                                                  "debe ser una de estas opciones: 'learning' o 'experienced'"]


def test_engine_part_names_and_sources_read_in_spanish_in_the_reports():
    """A part the catalog lacks is named by the engine; its name, and every source tag, read in Spanish in a Spanish
    report; a shipped catalog name does too, while a name that is not word for word a shipped one stays as typed."""
    assert words.part_name("Wire, 10 AWG (not in the wire master)", "es") == \
        "Cable, 10 AWG (no está en el catálogo de cables)"
    assert words.part_name("Terminal X-9 (not in the lookup)", "es") == "Terminal X-9 (no está en la tabla de terminales)"
    assert words.part_name("Terminal X-9 (not in the lookup)", "en") == "Terminal X-9 (not in the lookup)"
    assert words.part_name("Wire, 10 AWG", "es") == "Cable, 10 AWG"
    assert words.part_name("Wire, 10 AWG", "en") == "Wire, 10 AWG"
    assert words.part_name("Our 10 AWG wire", "es") == "Our 10 AWG wire"
    from app import exports
    page = json.loads((LOCALES / "es.json").read_text(encoding="utf-8"))["source"]
    assert {re.sub(r"[ ()]+", "_", k).strip("_"): v for k, v in exports.SOURCES_ES.items()} == page
    assert exports.source_name("derived", "en") == "derived" and exports.source_name("mine", "es") == "mine"


def test_a_changed_entry_reads_in_spanish_past_its_setting_name():
    from app import exports
    assert exports._path("Tarifa de mano de obra por área › Panel area", "es") == \
        "Tarifa de mano de obra por área › Área de panel"
    assert exports._path("Método por tipo de producto › back", "es") == "Método por tipo de producto › Panel trasero"
    # A shipped step id and a field name read as the page names them (the Settings screen, the change list).
    assert exports._path("Tablas de métodos › formboard › buzz_test › minutes", "es") == \
        "Tablas de métodos › Arnés en formboard › Prueba de continuidad › Minutos"
    assert exports._path("Valores por defecto para una corrida › crew", "es") == \
        "Valores por defecto para una corrida › Cuadrilla"
    assert exports._path("Valores por defecto para una corrida › job_units", "es") == \
        "Valores por defecto para una corrida › Unidades en este trabajo"
    assert exports._path("Tablas de métodos › formboard › unit_weighed › percent", "es") == \
        "Tablas de métodos › Arnés en formboard › Pesado de la unidad › Porcentaje"
    assert exports._path("Tablas de métodos › formboard › my_step › 2", "es") == "Tablas de métodos › Arnés en formboard › My step › 2"
    assert exports._path("Labor rate per area › Panel area", "en") == "Labor rate per area › Panel area"
    # Its values too, when they are shipped keys or names; a number or a name someone wrote stays as it is.
    assert [exports._word(v, "es") for v in ("formboard", "standard", "Panel area", "learning", "Our cell", 3.5)] == \
        ["Arnés en formboard", "Tablero estándar", "Área de panel", "En aprendizaje (minutos de la tabla)", "Our cell",
         3.5]
    assert exports._word("formboard", "en") == "Formboard"


def test_the_page_language_header_turns_every_refusal_spanish(server):
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=30)
    conn.request("GET", "/api/results/999", headers={"x-page-language": "es"})
    response = conn.getresponse()
    assert (response.status, json.loads(response.read())) == (404, {"detail": "No existe ese resultado."})
    conn.close()


def test_the_seed_version_note_is_the_one_the_page_translates(server):
    status, versions = call(server, "GET", "/api/settings/versions")
    assert versions[-1]["note"] == words.SHIPPED_VERSION_NOTE[0]
