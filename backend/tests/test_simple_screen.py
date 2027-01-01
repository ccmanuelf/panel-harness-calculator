"""The simple first screen through the real API: it sends the planner's own request body for the same order (the
job's wire list, the week's demand and the people in each shop area; every other field blank) to the planner's live
answer route, so its figures are the planner's. Its guide example is read from the guide text in both languages and
checked here against the real server; the body the screen builds from that example is checked by
frontend/tests/unit/simple.test.ts.

The bodies below are built the way frontend/src/lib/simple.ts builds them: blank fields as the planner sends them
(lib/run.ts toInputs), and the people typed once for each shop area, Engineering left to its setting. The untouched
sample says so with `sample: true` and carries its own method (app/sample.py); a test asks for that flag by name
(`flag=True`), so a body with the sample's words and list but no flag is the sample's list sent as an order of the
person's own, on the site's method."""

import http.client
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from app import sample
from test_api import call

ROOT = Path(__file__).resolve().parents[2]
GUIDES = {lang: ROOT / "frontend" / "src" / "guide" / f"{lang}.md" for lang in ("en", "es")}
SIMPLE_TS = ROOT / "frontend" / "src" / "lib" / "simple.ts"
RUN_TS = ROOT / "frontend" / "src" / "lib" / "run.ts"
LISTS = {"sample": ROOT / "examples" / "sample-control-cabinet.csv", "example": ROOT / "examples" / "example-wire-list.csv"}
SAMPLE_WORDS = {"name": "Sample control cabinet", "product": "Control cabinet, model CC-500",
                "description": "Made-up product for the published sample cabinet"}
SHOP = {"formboard": ["Formboard area", "Panel area"], "point_to_point": ["Panel area"]}

KEYS = {
    "en": {"Wire list": "list", "Method": "method", "Units this week": "demand", "People in each shop area": "people",
           "Plan year": "year", "Expect": "expect"},
    "es": {"Lista de cables": "list", "Método": "method", "Unidades esta semana": "demand",
           "Personas en cada área del taller": "people", "Año del plan": "year", "Esperado": "expect"},
}
VALUES = {"en": {"sample": "sample", "example": "example", "formboard": "formboard", "point-to-point": "point_to_point"},
          "es": {"muestra": "sample", "ejemplo": "example", "formboard": "formboard", "punto a punto": "point_to_point"}}
EXPECT = {
    "en": {"units a week at the limit": "limit", "units a week short": "short", "units a week to spare": "spare",
           "formboard area people needed": "need:Formboard area", "panel area people needed": "need:Panel area"},
    "es": {"unidades por semana en el límite": "limit", "unidades por semana que faltan": "short",
           "unidades por semana que sobran": "spare", "personas necesarias en el área de formboard": "need:Formboard area",
           "personas necesarias en el área de panel": "need:Panel area"},
}


def simple_body(wire_list: str, method: str, demand=None, people=None, sample: bool = False, plan_year=None,
                flag: bool = False) -> dict:
    """The body the simple screen sends: the planner's body with only the list, the demand and the shop areas' people
    filled in (plan_year only where a test stands in for the current year). The untouched sample's flag goes only where
    a test asks for it (flag=True); its people then go to the shop areas of the method given here, which the sample's
    tests give as its own."""
    words = SAMPLE_WORDS if sample else {"name": "", "product": "", "description": ""}
    return {**words, "product_type": None, "demand": demand, "plan_year": plan_year,
            "headcount": {area: people for area in SHOP[method]} if people is not None else {},
            "estimated_elevations": None, "estimated_jumpers": None, "labeling": None, "cutting": None, "crew": None,
            "job_units": None, "length_unit": "ft", "wire_list": {"format": "text", "content": wire_list, "filename": ""},
            "overrides": {}, **({"sample": True} if flag else {})}


def limit_units(view: dict) -> float:
    return next(f["value"] for step in view["math"] for f in step["formulas"] if f["code"] == "limit_units")


def set_method(server, method: str | None) -> None:
    status, s = call(server, "GET", "/api/settings")
    methods = {**s["settings"]["method_by_product"]["value"], "standard": method}
    status, _ = call(server, "PUT", "/api/settings", {"changes": {"method_by_product": {"value": methods}},
                                                     "note": "Method for the simple screen tests"})
    assert status == 200


def test_a_fresh_install_stops_an_order_of_the_persons_own_as_it_stops_the_planner(server):
    """Spec S1: no product type has a method, so an order of the person's own stops with the planner's code and words.
    Here it is the sample's list and words without the sample's flag, as the page sends it once anything changed."""
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=30)
    body = simple_body(LISTS["sample"].read_text(), "formboard", sample=True)
    conn.request("POST", "/api/preview", body=json.dumps(body), headers={"content-type": "application/json"})
    response = conn.getresponse()
    detail = json.loads(response.read())["detail"]
    conn.close()
    assert response.status == 422
    assert response.getheader("X-Problem") == "method-not-set"
    assert detail == "Method per product type for Standard panel is not set."


@pytest.fixture
def in_2026(monkeypatch):
    """The sample leaves the plan year blank, so it takes the current year: these tests hold it at 2026 (48 h a week),
    so their figures do not move with the calendar. The server runs in this process, so it reads the same date."""
    from datetime import date

    from app import api

    class Today(date):
        @classmethod
        def today(cls):
            return date(2026, 12, 23)

    monkeypatch.setattr(api, "date", Today)


def sample_answer(server, demand=None, people=None) -> tuple[int, dict]:
    body = simple_body(LISTS["sample"].read_text(), "point_to_point", demand, people, sample=True, flag=True)
    return call(server, "POST", "/api/preview", body)


def gap(view: dict) -> Decimal:
    """Units a week short (positive) or to spare (negative), from the two figures as shown, as the screen does."""
    limit = Decimal(str(limit_units(view))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    demand = Decimal(str(view["result"]["demand"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return demand - limit


def test_on_a_fresh_install_the_untouched_sample_answers_on_its_own_method(server, in_2026):
    """The owner, Dec 23, 2026: "Sample carries method", "Point-to-point"; Jan 1, 2027: "Sample experienced". With no
    method set, the sample with the simple screen's week (1 unit, 3 people in its shop area) answers instead of
    stopping: point-to-point with an experienced crew, the Panel area the limit, 0.78 units a week to spare (it was 0.25
    short on the learning crew); both changes are recorded as the sample's, for this run only."""
    set_method(server, None)
    status, view = sample_answer(server, *sample_week())
    assert status == 200, view
    result = view["result"]
    assert result["method"] == "point_to_point"
    assert result["limit_area"] == "Panel area"
    assert {a["area"]: a["headcount"] for a in result["areas"]} == {"Engineering": 1, "Panel area": 3}
    assert result["crew"] == "experienced"
    assert gap(view) == Decimal("-0.78")
    assert view["result"]["plan_year"] == 2026
    [change] = [d for d in view["differs_from_default"] if d["key"] == "method_by_product"]
    assert change["value"]["standard"] == "point_to_point"
    assert (change["one_run"], change["scope"], change["sample_key"]) == (True, "sample", "standard")
    [crew] = [d for d in view["differs_from_default"] if d["key"] == "run_defaults"]
    assert (crew["value"]["crew"], crew["default"]["crew"]) == ("experienced", "learning")
    assert (crew["one_run"], crew["scope"], crew["sample_key"]) == (True, "sample", "crew")
    # The planner's own sample (its week blank) answers on the same method, its areas at the default of one person.
    status, planners = sample_answer(server)
    assert status == 200, planners
    assert planners["result"]["method"] == "point_to_point"
    assert planners["result"]["crew"] == "experienced"
    assert {a["area"]: a["headcount"] for a in planners["result"]["areas"]} == {"Engineering": 1, "Panel area": 1}
    # Nothing was saved: the site still sets no method, and its runs still default to the learning crew.
    status, s = call(server, "GET", "/api/settings")
    assert s["settings"]["method_by_product"]["value"]["standard"] is None
    assert s["settings"]["run_defaults"]["value"]["crew"] == "learning"


def test_where_the_site_set_formboard_the_untouched_sample_still_answers_on_its_own_method(server, in_2026):
    """While the sample is untouched it uses its own method even where a site set another, as the cutting room's sample
    plies override the site's; the result says so, and an order of the person's own takes the site's formboard."""
    set_method(server, "formboard")
    status, view = sample_answer(server, *sample_week())
    assert status == 200, view
    assert view["result"]["method"] == "point_to_point"
    assert view["result"]["limit_area"] == "Panel area"
    assert gap(view) == Decimal("-0.78")
    [change] = [d for d in view["differs_from_default"] if d["key"] == "method_by_product"]
    assert (change["scope"], change["sample_key"], change["value"]["standard"]) == ("sample", "standard", "point_to_point")
    # The same order with the flag dropped (as after an edit) is the person's own: the site's formboard, 0.48 to spare.
    demand, people = sample_week()
    own = simple_body(LISTS["sample"].read_text(), "formboard", demand, people, sample=True)
    status, mine = call(server, "POST", "/api/preview", own)
    assert status == 200, mine
    assert mine["result"]["method"] == "formboard"
    assert mine["result"]["crew"] == "learning"
    assert gap(mine) == Decimal("-0.48")
    assert all("scope" not in d for d in mine["differs_from_default"])


def test_on_a_fresh_install_an_edited_sample_meets_the_method_stop(server):
    """Any change makes the order the person's own, which needs the configurator's method: the page drops the flag, so
    the edited sample stops. A flag sent with an order that is no longer the sample is refused, never applied."""
    set_method(server, None)
    demand, people = sample_week()
    edited = simple_body(LISTS["sample"].read_text(), "point_to_point", 2, people, sample=True, plan_year=2026)
    status, detail = call(server, "POST", "/api/preview", edited)
    assert status == 422
    assert detail["detail"] == "Method per product type for Standard panel is not set."
    for change in ({"demand": 2}, {"plan_year": 2026}, {"crew": "experienced"}, {"product_type": "standard"},
                   {"headcount": {"Panel area": 4}}, {"headcount": {"Formboard area": 3}}, {"length_unit": "m"},
                   {"wire_list": {"format": "text", "content": LISTS["sample"].read_text() + "\n", "filename": ""}},
                   {"wire_list": {"format": "text", "content": LISTS["example"].read_text(), "filename": ""}}):
        body = simple_body(LISTS["sample"].read_text(), "point_to_point", demand, people, sample=True, flag=True) | change
        status, detail = call(server, "POST", "/api/preview?lang=es", body)
        assert status == 422, change
        assert detail["detail"] == "La corrida ya no es la muestra: envíela sin la opción de muestra.", change


def test_a_saved_sample_run_keeps_the_sample_and_marks_only_its_own_entry(server, in_2026):
    """Saved, the sample's run keeps its flag in its inputs and the method as the sample's; the reports mark only the
    product type the sample set ("the sample's own, this run only"), not an entry the site set for another one, and
    mark the sample's crew the same way."""
    status, s = call(server, "GET", "/api/settings")
    methods = {**s["settings"]["method_by_product"]["value"], "standard": None, "back": "formboard"}
    status, _ = call(server, "PUT", "/api/settings", {"changes": {"method_by_product": {"value": methods}},
                                                     "note": "Back panel on formboard for the sample test"})
    assert status == 200
    body = simple_body(LISTS["sample"].read_text(), "point_to_point", *sample_week(), sample=True, flag=True)
    status, saved = call(server, "POST", "/api/runs", body)
    assert status == 201, saved
    assert saved["inputs"]["sample"] is True
    assert saved["result"]["method"] == "point_to_point"
    for lang, setting, mark, own in (
            ("en", "Method per product type ›", "the sample's own, this run only", "Standard,"),
            ("es", "Método por tipo de producto ›", "propio de la muestra, solo esta corrida", "Tablero estándar")):
        status, csv = call(server, "GET", f"/api/results/{saved['id']}/export/csv?lang={lang}")
        assert status == 200
        rows = [line for line in csv.decode().splitlines() if line.startswith(setting)]
        assert len(rows) == 2, rows  # the sample's product type, and the back panel the site set
        assert [own in line for line in rows] == [mark in line for line in rows], rows
        assert sum(mark in line for line in rows) == 1, rows
    crew = {"en": ("Defaults for a run › Crew,Learning,Experienced,", "the sample's own, this run only"),
            "es": ("Valores por defecto para una corrida › Cuadrilla,En aprendizaje (minutos de la tabla),Con experiencia,",
                   "propio de la muestra, solo esta corrida")}
    for lang, (row, mark) in crew.items():
        status, csv = call(server, "GET", f"/api/results/{saved['id']}/export/csv?lang={lang}")
        [line] = [line for line in csv.decode().splitlines() if line.startswith(row)]
        assert mark in line, line
    set_method(server, None)


def test_the_samples_method_week_and_list_are_the_pages():
    """The server's sample (app/sample.py) is the page's: its method (lib/run.ts SAMPLE_METHOD), its crew (SAMPLE_CREW),
    its week (lib/simple.ts SAMPLE_WEEK) and the shipped wire list the page carries."""
    found = re.search(r"export const SAMPLE_METHOD = '(\w+)'", RUN_TS.read_text())
    assert found and found[1] == sample.SAMPLE_METHOD == "point_to_point"
    found = re.search(r"export const SAMPLE_CREW = '(\w+)'", RUN_TS.read_text())
    assert found and found[1] == sample.SAMPLE_CREW == "experienced"
    assert sample_week() == (sample.SAMPLE_WEEK["demand"], sample.SAMPLE_WEEK["people"])
    for path in (LISTS["sample"], ROOT / "frontend" / "src" / "sample" / "sample-control-cabinet.csv"):
        assert sample.list_digest(path.read_bytes().decode()) == sample.SAMPLE_LIST_SHA256


@pytest.mark.parametrize("method", ["formboard", "point_to_point"])
def test_the_simple_screen_and_the_planner_lead_with_the_same_figure(server, method):
    """The headline (units a week at the limiting area) for the sample and a few other orders, sent the simple
    screen's way and the planner's way with every people field typed (Engineering at its default of one person)."""
    set_method(server, method)
    orders = [("sample", None, None, True), ("sample", *sample_week(), True), ("sample", 2, 3, False), ("example", 4, 1, False), ("example", 40, 0.5, False),
              ("sample", 1_000, 25, False)]
    for name, demand, people, sample in orders:
        wire = LISTS[name].read_text()
        body = simple_body(wire, method, demand, people, sample)
        status, simple = call(server, "POST", "/api/preview", body)
        assert status == 200, simple
        typed = dict(body, headcount={"Engineering": 1, **{a: (people if people is not None else 1) for a in SHOP[method]}})
        status, planner = call(server, "POST", "/api/preview", typed)
        assert status == 200, planner
        assert limit_units(simple) == limit_units(planner), (name, demand, people)
        assert simple["result"]["limit_area"] == planner["result"]["limit_area"]
        assert [a["units_per_week"] for a in simple["result"]["areas"]] == [a["units_per_week"] for a in planner["result"]["areas"]]
        # Engineering kept its setting: one person, taken from Defaults for a run and named as a default.
        assert {"key": "headcount:Engineering", "value": 1, "unit": "people"} in simple["result"]["defaults_used"]


def sample_week() -> tuple[float, float]:
    """The week the simple screen's sample comes with (frontend/src/lib/simple.ts SAMPLE_WEEK): units, people."""
    found = re.search(r"SAMPLE_WEEK = \{ demand: '([\d.]+)', people: '([\d.]+)' \}", SIMPLE_TS.read_text())
    assert found, "SAMPLE_WEEK not found in lib/simple.ts"
    return float(found[1]), float(found[2])


@pytest.mark.parametrize(("method", "limit_area", "verdict", "gap"),
                         [("formboard", "Formboard area", "spare", "0.48"), ("point_to_point", "Panel area", "short", "0.25")])
def test_the_simple_screen_sample_reads_as_a_real_week(server, method, limit_area, verdict, gap):
    """The owner, Dec 23: the sample comes with a week's demand and crew filled in, so it reads like a real week (one
    unit, three people in each shop area). Through the real server, in the 2026 plan year (48 h a week), the sample's
    answer names the limiting area and what is to spare or short; Engineering keeps its setting of one person."""
    set_method(server, method)
    demand, people = sample_week()
    assert (demand, people) == (1, 3)
    body = simple_body(LISTS["sample"].read_text(), method, demand, people, sample=True, plan_year=2026)
    status, view = call(server, "POST", "/api/preview", body)
    assert status == 200, view
    result = view["result"]
    assert result["limit_area"] == limit_area
    assert {a["area"]: a["headcount"] for a in result["areas"]} == {"Engineering": 1, **{a: 3 for a in SHOP[method]}}
    limit = Decimal(str(limit_units(view))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    shown = Decimal(str(result["demand"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    assert (limit - shown if verdict == "spare" else shown - limit) == Decimal(gap)
    assert all(a["units_per_week"] > 0 for a in result["areas"])


def blocks(text: str) -> list[str]:
    return re.findall(r"^```simple\n(.*?)^```$", text, flags=re.S | re.M)


def parse(block: str, lang: str) -> tuple[dict, list[tuple[str, str]]]:
    run, expects = {}, []
    for line in block.strip().splitlines():
        label, value = (s.strip() for s in line.split(":", 1))
        head = next(k for k in KEYS[lang] if label == k or label.startswith(k + " "))
        key = KEYS[lang][head]
        if key == "expect":
            expects.append((EXPECT[lang][label[len(head):].strip()], value.split()[0]))
        elif key in ("list", "method"):
            run[key] = VALUES[lang][value]
        else:
            run[key] = float(value)
    return run, expects


def check(server, block: str, lang: str) -> None:
    run, expects = parse(block, lang)
    assert expects
    set_method(server, run["method"])
    body = simple_body(LISTS[run["list"]].read_text(), run["method"], run["demand"], run["people"],
                       plan_year=int(run["year"]))
    status, view = call(server, "POST", "/api/preview", body)
    assert status == 200, view
    areas = {a["area"]: a for a in view["result"]["areas"]}
    limit = Decimal(str(limit_units(view))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    demand = Decimal(str(view["result"]["demand"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    for what, number in expects:
        kind, _, area = what.partition(":")
        value = {"limit": lambda: limit, "short": lambda: demand - limit, "spare": lambda: limit - demand,
                 "need": lambda: Decimal(str(areas[area]["headcount_needed"]))}[kind]()
        assert value == Decimal(number), f"{lang}: {what} {value} vs {number}"


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_guide_example_for_the_simple_screen_is_what_the_server_answers(server, lang):
    found = blocks(GUIDES[lang].read_text())
    assert len(found) == 1
    check(server, found[0], lang)


def test_both_guides_carry_the_same_simple_example_and_an_altered_one_fails(server):
    en, es = (blocks(GUIDES[lang].read_text())[0] for lang in ("en", "es"))
    numbers = re.compile(r"\d+(?:\.\d+)?")
    assert numbers.findall(en) == numbers.findall(es)
    with pytest.raises(AssertionError):
        check(server, en.replace("0.58", "0.59"), "en")
