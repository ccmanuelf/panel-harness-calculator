"""The User Guide's worked example is a test: its inputs and results are read from the guide's own text, in both
languages, and run through the same code a run uses. Changing the guide or the code alone fails it."""

import json
import re
from pathlib import Path

import pytest

from app.engine.calc import calculate
from app.engine.wirelist import parse_text
from app.settings_store import seed_settings

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "example-wire-list.csv"

# What each number in the example means, in the order the guide gives them, per language.
PATTERNS = {
    "en": r"(?P<demand>\d+) panels per week, plan year (?P<year>\d{4}), one person per area, (?P<elev>\d+) estimated "
          r"elevations.*?gives (?P<total>[\d.]+) minutes per panel\. The formboard area takes (?P<fb>[\d.]+) of them; "
          r"at (?P<eff>\d+) % target efficiency and (?P<hours>\d+) hours per person-week it can make (?P<upw>[\d.]+) "
          r"panels per week",
    "es": r"(?P<demand>\d+) tableros por semana, año (?P<year>\d{4}), una persona por área, (?P<elev>\d+) elevaciones "
          r"estimadas.*?da (?P<total>[\d.]+) minutos por tablero\. El área de formboard lleva (?P<fb>[\d.]+) de ellos; "
          r"con (?P<eff>\d+) % de eficiencia meta y (?P<hours>\d+) horas por persona a la semana puede hacer "
          r"(?P<upw>[\d.]+) tableros por semana",
}


def guide_example(lang: str) -> dict[str, float]:
    text = json.loads((ROOT / "frontend" / "src" / "locales" / f"{lang}.json").read_text())["guide"]["example"]
    match = re.search(PATTERNS[lang], text)
    assert match, f"the {lang} guide example no longer reads as the test expects"
    return {k: float(v) for k, v in match.groupdict().items()}


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_guide_example_is_what_the_code_gives(lang):
    g = guide_example(lang)
    s = seed_settings()
    s["method_by_product"]["value"]["standard"] = "formboard"
    result = calculate(parse_text(EXAMPLE.read_text()), s, product_type="standard", demand=int(g["demand"]),
                       plan_year=int(g["year"]), labeling="customer_file", cutting="manual",
                       estimated_elevations=int(g["elev"]),
                       headcount={"Engineering": 1, "Formboard area": 1, "Panel area": 1})
    area = next(a for a in result["areas"] if a["area"] == "Formboard area")
    assert result["total_minutes"] == pytest.approx(g["total"], abs=5e-7)  # exact to the 6 decimals shown
    assert area["minutes"] == pytest.approx(g["fb"], abs=5e-6)  # exact to the 5 decimals shown
    assert area["efficiency"] * 100 == pytest.approx(g["eff"])
    assert area["hours_per_week"] == g["hours"]
    assert area["units_per_week"] == pytest.approx(g["upw"], abs=0.005)  # shown to 2 decimals
    assert result["limit_area"] == "Formboard area"
