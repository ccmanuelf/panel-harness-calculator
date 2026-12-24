"""The worked examples in the User Guide pass as tests, read from the guide text in both languages.

Each ```example block is parsed, run through the engine with the seed settings, and every "Expect" line is compared
to the result to the decimals the guide shows (tolerance: half a unit in the last decimal shown). The examples after
the "For PowerUser and Admin" heading are the PowerUser guide's, which only PowerUser and Admin see."""

import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app import mathview
from app.engine.calc import calculate
from app.engine.wirelist import parse_text
from app.settings_store import seed_settings

ROOT = Path(__file__).resolve().parents[2]
GUIDES = {lang: ROOT / "frontend" / "src" / "guide" / f"{lang}.md" for lang in ("en", "es")}
LISTS = {"example": ROOT / "examples" / "example-wire-list.csv",
         "sample": ROOT / "examples" / "sample-control-cabinet.csv"}
POWER = {"en": "## For PowerUser and Admin", "es": "## Para Usuario avanzado y Administrador"}

KEYS = {
    "en": {"Wire list": "list", "Method": "method", "Demand": "demand", "People per area": "people",
           "Estimated elevations": "elevations", "Plan year": "year", "Crew": "crew",
           "Units in this job": "job_units", "Expect": "expect"},
    "es": {"Lista de cables": "list", "Método": "method", "Demanda": "demand", "Personas por área": "people",
           "Elevaciones estimadas": "elevations", "Año del plan": "year", "Cuadrilla": "crew",
           "Unidades en este trabajo": "job_units", "Esperado": "expect"},
}
VALUES = {"en": {"example": "example", "sample": "sample", "formboard": "formboard", "point-to-point": "point_to_point",
                 "learning": "learning", "experienced": "experienced"},
          "es": {"ejemplo": "example", "muestra": "sample", "formboard": "formboard", "punto a punto": "point_to_point",
                 "en aprendizaje": "learning", "con experiencia": "experienced"}}
EXPECT = {
    "en": {"minutes per unit": "total", "engineering minutes": "min:Engineering",
           "formboard area minutes": "min:Formboard area", "panel area minutes": "min:Panel area",
           "formboard area units a week": "upw:Formboard area", "panel area units a week": "upw:Panel area",
           "units a week at the limit": "limit", "formboard area people needed": "need:Formboard area",
           "wire per unit": "wire", "terminals per unit": "terms", "tie wraps per unit": "ties",
           "labor cost per unit": "labor_cost", "material cost per unit": "material_cost",
           "cost per unit": "unit_cost"},
    "es": {"minutos por unidad": "total", "minutos de ingeniería": "min:Engineering",
           "minutos del área de formboard": "min:Formboard area", "minutos del área de panel": "min:Panel area",
           "unidades por semana del área de formboard": "upw:Formboard area",
           "unidades por semana del área de panel": "upw:Panel area",
           "unidades por semana en el límite": "limit",
           "personas necesarias en el área de formboard": "need:Formboard area",
           "cable por unidad": "wire", "terminales por unidad": "terms", "cinchos por unidad": "ties",
           "costo de mano de obra por unidad": "labor_cost", "costo de material por unidad": "material_cost",
           "costo por unidad": "unit_cost"},
}


def blocks(text: str) -> list[str]:
    return re.findall(r"^```example\n(.*?)^```$", text, flags=re.S | re.M)


def parse(block: str, lang: str) -> tuple[dict, list[tuple[str, str]]]:
    # A line the example leaves out takes what a blank field takes in the app, the current year for the plan year.
    run = {"list": "example", "method": "formboard", "demand": 1.0, "people": 1, "elevations": None,
           "year": float(date.today().year), "crew": "learning", "job_units": 1.0}
    expects = []
    for line in block.strip().splitlines():
        label, value = (s.strip() for s in line.split(":", 1))
        head = next((k for k in KEYS[lang] if label == k or label.startswith(k + " ")), None)
        if head is None:
            raise ValueError(f"unknown line {line!r}")
        key = KEYS[lang][head]
        if key == "expect":
            expects.append((EXPECT[lang][label[len(head):].strip()], value.split()[0].replace(",", "")))
        elif key in ("list", "method", "crew"):
            run[key] = VALUES[lang][value]
        else:
            run[key] = float(value)
    return run, expects


def actual(r: dict, what: str) -> float:
    areas = {a["area"]: a for a in r["areas"]}
    v = mathview.values(r, "en", "us", True)
    kind, _, area = what.partition(":")
    return {
        "total": lambda: r["total_minutes"],
        "min": lambda: areas[area]["minutes"],
        "upw": lambda: areas[area]["units_per_week"],
        "need": lambda: areas[area]["headcount_needed"],
        "limit": lambda: v["limit_units"],
        "wire": lambda: v["wire_total"],
        "terms": lambda: v["terms_total"],
        "ties": lambda: sum(x for k, x in v.items() if k.startswith("ties_size_")),
        "labor_cost": lambda: v["labor_cost"],
        "material_cost": lambda: v["material_cost"],
        "unit_cost": lambda: v["unit_cost"],
    }[kind]()


def check(block: str, lang: str) -> None:
    run, expects = parse(block, lang)
    assert expects, "an example needs at least one Expect line"
    s = seed_settings()
    s["method_by_product"]["value"]["standard"] = run["method"]
    areas = set(s["area_map"]["value"][run["method"]].values())
    r = calculate(parse_text(LISTS[run["list"]].read_text()), s, product_type="standard", demand=run["demand"],
                  plan_year=int(run["year"]), labeling="customer_file", cutting="manual",
                  headcount={a: run["people"] for a in areas}, estimated_elevations=run["elevations"],
                  crew=run["crew"], job_units=run["job_units"])
    for what, number in expects:
        exponent = Decimal(number).as_tuple().exponent
        tolerance = 0.5 * 10 ** exponent if isinstance(exponent, int) and exponent < 0 else 0
        value = actual(r, what)
        assert value == pytest.approx(float(number), abs=tolerance + 1e-12), f"{lang}: {what} {value} vs {number}"


EXAMPLES = [(lang, i, b) for lang, path in GUIDES.items() for i, b in enumerate(blocks(path.read_text()))]


@pytest.mark.parametrize(("lang", "index", "block"), EXAMPLES, ids=[f"{lang}-{i + 1}" for lang, i, _ in EXAMPLES])
def test_guide_example_matches_the_engine(lang: str, index: int, block: str) -> None:
    check(block, lang)


def test_both_guides_carry_the_same_examples() -> None:
    en, es = (blocks(GUIDES[lang].read_text()) for lang in ("en", "es"))
    assert len(en) == len(es) == 7
    numbers = re.compile(r"\d+(?:\.\d+)?")
    for a, b in zip(en, es, strict=True):
        assert numbers.findall(a) == numbers.findall(b)


def test_the_poweruser_part_has_its_own_worked_examples() -> None:
    for lang, path in GUIDES.items():
        text = path.read_text()
        assert text.count(POWER[lang]) == 1, lang
        power = text.split(POWER[lang], 1)[1]
        assert len(blocks(power)) == 2 and "cost" in blocks(power)[0].lower(), lang


def test_every_example_names_its_plan_year() -> None:
    """The figures depend on the hours per person-week, which follow the plan year; a reader in the browser gets the
    current year unless the example tells them which year to type."""
    for lang, path in GUIDES.items():
        for block in blocks(path.read_text()):
            assert any(line.startswith(("Plan year:", "Año del plan:")) for line in block.splitlines()), (lang, block)


def test_an_altered_example_fails() -> None:
    block = blocks(GUIDES["en"].read_text())[2].replace("29.81", "29.91")
    with pytest.raises(AssertionError):
        check(block, "en")


def test_each_section_stays_short() -> None:
    """About 150 words per feature, worked examples not counted (CLAUDE.md, User Guide)."""
    for lang, path in GUIDES.items():
        text = re.sub(r"```example\n.*?```", "", path.read_text(), flags=re.S)
        for section in re.split(r"^## ", text, flags=re.M)[1:]:
            title, _, body = section.partition("\n")
            assert len(body.split()) <= 200, (lang, title, len(body.split()))


def test_an_altered_crew_example_fails() -> None:
    block = next(b for b in blocks(GUIDES["en"].read_text()) if "Crew:" in b).replace("133.3091", "133.4091")
    with pytest.raises(AssertionError):
        check(block, "en")


BARE_THOUSAND = re.compile(r"(?<![\d.,])\d{4,}(?![\d,])")
YEAR = re.compile(r"20\d\d")


def test_no_guide_number_of_a_thousand_or_more_lacks_its_separator() -> None:
    """The guide writes every number of 1,000 or more with the thousands separator ("8,460.6"), as the screen, the
    PDF and the workbook print it; a year ("2027") is the one number written bare."""
    for lang, path in GUIDES.items():
        bare = [n for n in BARE_THOUSAND.findall(path.read_text()) if not YEAR.fullmatch(n)]
        assert bare == [], lang
