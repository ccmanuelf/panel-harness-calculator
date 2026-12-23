"""The simple first screen through the real API: it sends the planner's own request body for the same order (the
job's wire list, the week's demand and the people in each shop area; every other field blank) to the planner's live
answer route, so its figures are the planner's. Its guide example is read from the guide text in both languages and
checked here against the real server; the body the screen builds from that example is checked by
frontend/tests/unit/simple.test.ts.

The bodies below are built the way frontend/src/lib/simple.ts builds them: blank fields as the planner sends them
(lib/run.ts toInputs), and the people typed once for each shop area, Engineering left to its setting."""

import http.client
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from test_api import call

ROOT = Path(__file__).resolve().parents[2]
GUIDES = {lang: ROOT / "frontend" / "src" / "guide" / f"{lang}.md" for lang in ("en", "es")}
SIMPLE_TS = ROOT / "frontend" / "src" / "lib" / "simple.ts"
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


def simple_body(wire_list: str, method: str, demand=None, people=None, sample: bool = False, plan_year=None) -> dict:
    """The body the simple screen sends: the planner's body with only the list, the demand and the shop areas' people
    filled in (plan_year only where a test stands in for the current year)."""
    words = SAMPLE_WORDS if sample else {"name": "", "product": "", "description": ""}
    return {**words, "product_type": None, "demand": demand, "plan_year": plan_year,
            "headcount": {area: people for area in SHOP[method]} if people is not None else {},
            "estimated_elevations": None, "estimated_jumpers": None, "labeling": None, "cutting": None, "crew": None,
            "job_units": None, "length_unit": "ft", "wire_list": {"format": "text", "content": wire_list, "filename": ""},
            "overrides": {}}


def limit_units(view: dict) -> float:
    return next(f["value"] for step in view["math"] for f in step["formulas"] if f["code"] == "limit_units")


def set_method(server, method: str | None) -> None:
    status, s = call(server, "GET", "/api/settings")
    methods = {**s["settings"]["method_by_product"]["value"], "standard": method}
    status, _ = call(server, "PUT", "/api/settings", {"changes": {"method_by_product": {"value": methods}},
                                                     "note": "Method for the simple screen tests"})
    assert status == 200


def test_a_fresh_install_stops_the_simple_screen_as_it_stops_the_planner(server):
    """Spec S1: no product type has a method, so the sample's answer stops with the planner's code and words."""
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
