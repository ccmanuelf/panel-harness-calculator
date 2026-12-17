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
