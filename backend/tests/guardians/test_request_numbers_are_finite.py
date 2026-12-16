"""Guardian: every number a request carries is declared finite.

Pydantic takes "inf" and "nan" for a float unless the field says allow_inf_nan=False, and one of them in a run's
demand or headcount turned into a 500 or a result of nan. The fix put the flag on every field; this keeps it there.
"""

from __future__ import annotations

import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
FIXTURE = BACKEND / "tests" / "fixtures" / "infinite_float_field.py"
# A field or alias declared as a float: `name: float ...` or `Name = Annotated[float, ...]`.
FLOAT_FIELD = re.compile(r"^\s*\w+\s*(:\s*(Annotated\[)?|=\s*Annotated\[)float\b")
# Allowed exceptions, each with its reason. None so far.
ALLOWED: dict[str, str] = {}


def hits(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    if "pydantic" not in text:
        return []  # only request models are in scope; the engine's own numbers are checked by its rules
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        place = f"{path.relative_to(BACKEND)}:{number}"
        if FLOAT_FIELD.search(line) and "allow_inf_nan=False" not in line and place not in ALLOWED:
            found.append(f"{place}: add allow_inf_nan=False to this number's Field")
    return found


def test_every_request_number_is_declared_finite():
    found = [h for path in sorted((BACKEND / "app").rglob("*.py")) for h in hits(path)]
    assert found == [], "\n".join(found)


def test_the_guardian_still_flags_its_fixture():
    assert hits(FIXTURE), "the guardian no longer catches the pattern it exists for"
