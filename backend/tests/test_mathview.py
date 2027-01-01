"""The math behind every number: each formula, worked from its named values, lands on the figure the calculation
produced, at full precision, so the math, the tables and the exports never differ in the last digit (visual standard
rule 16; conventions note v1.4, section 8)."""

import itertools
import math
import re
from pathlib import Path

import pytest

from app import mathview
from app.engine.calc import calculate
from app.engine.wirelist import parse_text
from app.settings_store import seed_settings

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"
SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "sample-control-cabinet.csv"
PEOPLE = {"Engineering": 1, "Formboard area": 1, "Panel area": 1}


def run(method="formboard", legacy=False, curve="linear", cutting="manual", demand=4, people=None, rows=None):
    s = seed_settings()
    s["method_by_product"]["value"]["standard"] = method
    s["ramp_curve"]["value"] = curve
    rows = rows if rows is not None else parse_text(EXAMPLE.read_text())
    return calculate(rows, s, product_type="standard", demand=demand, plan_year=2027, labeling="customer_file",
                     cutting=cutting, headcount=people or PEOPLE, estimated_elevations=2, legacy=legacy)


CASES = list(itertools.product(["formboard", "point_to_point"], [False, True], ["linear", "slow", "quick", "none"],
                               ["us", "metric"], ["manual", "automatic"]))


@pytest.mark.parametrize("method,legacy,curve,units,cutting", CASES)
def test_every_formula_lands_on_the_calculated_number(method, legacy, curve, units, cutting):
    b = mathview.build(run(method, legacy, curve, cutting), "en", units, shows_costs=True)
    checked = 0
    for step in b.steps:
        for f in step["formulas"]:
            assert f.computed == pytest.approx(f.exact, rel=1e-9, abs=1e-9), f.label
            assert f.value == f.exact
            checked += 1
    assert checked >= 60


def test_the_sample_cabinet_lands_too():
    b = mathview.build(run(rows=parse_text(SAMPLE.read_text()), demand=10), "en", "us", True)
    assert all(f.computed == pytest.approx(f.exact, rel=1e-9, abs=1e-9) for st in b.steps for f in st["formulas"])


def test_the_answers_are_the_engines_figures():
    r = run()
    v = mathview.values(r, "en", "us", True)
    assert v["limit_units"] == min(a["units_per_week"] for a in r["areas"])
    assert v["total_min"] == pytest.approx(r["total_minutes"], rel=1e-12)
    material = sum(line["cost"] for line in r["material"] if line.get("cost") is not None)
    assert v["labor_cost"] == pytest.approx(r["total_cost"], rel=1e-12)  # the engine's total cost is labor
    assert v["unit_cost"] == pytest.approx(r["total_cost"] + material, rel=1e-12)


def test_every_group_and_name_sits_in_parentheses():
    b = mathview.build(run(), "en", "us", True)
    f = next(f for st in b.steps for f in st["formulas"] if f.code == "units_week_a1")
    p = f.parts("en")
    assert mathview.as_text(p["formula"]) == (
        "Units per week, Engineering = (((People, Engineering) × (Hours per person-week, Engineering)) ÷ "
        "(Hours per unit, Engineering))")
    assert mathview.as_text(p["values"]).startswith("= (((1) × (46)) ÷ (1.4772")


def test_costs_stay_out_for_everyday_users():
    b = mathview.build(run(), "en", "us", shows_costs=False)
    assert "cost" not in [st["key"] for st in b.steps]
    codes = [f.code for st in b.steps for f in st["formulas"]]
    assert not any("cost" in c or "rate" in c or "price" in c for c in codes)


def test_spanish_words():
    titles = [st["title"] for st in mathview.steps(run(), "es", "metric", True)]
    assert "Capacidad, Ingeniería" in titles or any(t.startswith("Capacidad") for t in titles)
    text = " ".join(mathview.as_text(f["formula"]) for st in mathview.steps(run(), "es", "metric", True)
                    for f in st["formulas"])
    assert "Horas por unidad" in text and "Hours" not in text


def test_excel_formula_uses_names_and_keeps_parentheses():
    b = mathview.build(run(), "en", "us", True)
    f = next(f for st in b.steps for f in st["formulas"] if f.code == "units_week_a1")
    names = {q: q for q in ("people_a1", "hpw_a1", "h_unit_a1")}
    assert mathview.excel(f.term, names) == "(((people_a1)*(hpw_a1))/(h_unit_a1))"


@pytest.mark.parametrize("method,legacy,curve,units,cutting", CASES[::3])
def test_every_numbers_line_checks_by_hand_to_the_last_digit(method, legacy, curve, units, cutting):
    """Worked with a calculator from the numbers the line writes, each line lands on the result it writes."""
    b = mathview.build(run(method, legacy, curve, cutting), "en", units, shows_costs=True)
    checked = 0
    for step in b.steps:
        for f in step["formulas"]:
            # The line writes the page's thousands separator ("1,500"); the calculator takes the plain digits.
            line = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", mathview.as_text(f.parts("en")["values"]))
            body, _, shown = line[2:].rpartition(" = ")
            body = body.replace("×", "*").replace("÷", "/").replace("−", "-")
            body = re.sub(r"round up to a tenth of \(", "_tenth(", body)
            body = re.sub(r"round up of \(", "_up(", body)
            body = re.sub(r"smaller of \(", "min(", body)
            body = re.sub(r"rounded to two decimals of \(", "_cents(", body)
            by_hand = eval(body, {"_tenth": lambda x: math.ceil(round(x * 10, 9)) / 10,  # noqa: S307
                                  "_up": lambda x: math.ceil(round(x, 9)), "min": min,
                                  "_cents": lambda x: mathview.rounded(x, 2)})
            assert mathview.show_number(by_hand, f.decimals) == shown, (f.label, line)
            checked += 1
    assert checked > 60


@pytest.mark.parametrize("method,crew,units", list(itertools.product(["formboard", "point_to_point"],
                                                                      ["learning", "experienced"], [1, 3])))
def test_the_crew_and_the_units_in_a_job_land_too(method, crew, units):
    s = seed_settings()
    s["method_by_product"]["value"]["standard"] = method
    r = calculate(parse_text(EXAMPLE.read_text()), s, product_type="standard", demand=4, plan_year=2027,
                  labeling="customer_file", cutting="manual", headcount=PEOPLE, estimated_elevations=2, crew=crew,
                  job_units=units)
    b = mathview.build(r, "en", "us", True)
    formulas = [f for st in b.steps for f in st["formulas"]]
    assert all(f.computed == pytest.approx(f.exact, rel=1e-9, abs=1e-9) for f in formulas)
    job = next(f for f in formulas if f.code == "job_min_eng")
    assert job.exact == pytest.approx(r["engineering_job_minutes"])
    paced = [f for f in formulas if "Experienced crew pace" in mathview.as_text(f.parts("en")["formula"])]
    assert bool(paced) == (crew == "experienced")


def test_the_ramp_line_names_what_it_computes():
    # (target ÷ 100) × (week ÷ ramp weeks) is the straight-line ramp's efficiency that week, not the share of the way
    # to target (the Jan 1 audit): 0.17 in week 1 of 5 at 85 %, where the share of the way would be 0.2.
    assert mathview.N["ramp_l"] == ("Straight-line ramp efficiency, as a fraction",
                                    "Eficiencia de rampa lineal, como fracción")
