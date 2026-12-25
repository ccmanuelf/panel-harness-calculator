"""The shipped default settings: example values for a configurator to replace, each tagged with its source."""

from __future__ import annotations

import copy
import json
from functools import lru_cache
from pathlib import Path

SEED = Path(__file__).resolve().parent / "seed" / "defaults.json"


@lru_cache(maxsize=1)
def _seed() -> dict:
    return json.loads(SEED.read_text())["settings"]


def seed_settings() -> dict:
    """A fresh copy of the defaults, safe to change."""
    return copy.deepcopy(_seed())


def bounds(key: str) -> tuple[float, float] | None:
    """The shipped (min, max) of a numeric setting whose value sizes a loop or a list (the ramp's weeks), or None:
    the public demo's bounds on a one-run change. Read from the seed file, so a store saved before the bounds were
    added has them too."""
    entry = _seed().get(key, {})
    return (entry["min"], entry["max"]) if "min" in entry and "max" in entry else None
