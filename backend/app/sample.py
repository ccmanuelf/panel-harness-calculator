"""The sample cabinet a new person meets carries its own method, point-to-point wiring, and its own crew, experienced,
for its run only and only while it is untouched (the owner, Dec 23, 2026: "Sample carries method", "Point-to-point";
Jan 1, 2027: "Sample experienced"), the way the cutting room's sample carries its own plies. The crew makes the sample
answer near the published figures it is checked against; an order of the person's own still takes the learning crew
by default (docs/SETTLED.md, Dec 22). A fresh install sets no method (settled decision 1), so without this a first visitor met the
method stop instead of the sample's answer. Point-to-point fits the direct-wiring study the sample was checked against
(docs/SETTLED.md, Dec 19 rebuild, item 1). An order of the person's own still takes the method a configurator sets.

The page sends `sample: true` only while nothing has changed (a typed value, a pick or a one-run change drops it); the
server checks that the order is still the sample before it applies the method. The sample's wire list is the shipped
file (examples/sample-control-cabinet.csv, which the page carries as frontend/src/sample/), known here by its digest.
"""

from __future__ import annotations

import hashlib

from fastapi import HTTPException

SAMPLE_METHOD = "point_to_point"
SAMPLE_CREW = "experienced"
SAMPLE_LIST_SHA256 = "7faaff37b964eb71fcad666cb66f6e6508dbb969127a55e41b079949cf1212f8"  # its text with each line ending as "\n"
# The week the simple first screen's sample comes with (the page's lib/simple.ts SAMPLE_WEEK, which a test holds equal);
# the planner's own sample leaves both blank.
SAMPLE_WEEK = {"demand": 1, "people": 3}
# Fields the sample leaves blank on both screens: a value in any of them is a change, so the order is the person's own.
BLANK = ("product_type", "plan_year", "estimated_elevations", "estimated_jumpers", "labeling", "cutting", "crew",
         "job_units")


def list_digest(text: str) -> str:
    """A wire list's digest, its line endings read as "\n" (the shipped file ends its lines with "\r\n")."""
    return hashlib.sha256(text.replace("\r\n", "\n").encode()).hexdigest()


def is_sample(body, settings: dict) -> bool:
    """The order is the sample as shipped: its wire list in feet, pasted (not a file), every field it leaves blank still
    blank, no one-run change, and its week either blank (the planner's) or the simple screen's, in the areas its own
    method gives a line other than engineering."""
    wire = body.wire_list
    if wire.format != "text" or wire.filename or body.length_unit != "ft":
        return False
    if list_digest(wire.content) != SAMPLE_LIST_SHA256:
        return False
    if any(getattr(body, field) not in (None, "") for field in BLANK) or body.overrides:
        return False
    areas = settings["area_map"]["value"].get(SAMPLE_METHOD) or {}
    shop = {area for role, area in areas.items() if role != "engineering"} - {areas.get("engineering")}
    people = {k: v for k, v in body.headcount.items() if v is not None}
    if body.demand is None and not people:
        return True
    return body.demand == SAMPLE_WEEK["demand"] and set(people) <= shop and all(
        v == SAMPLE_WEEK["people"] for v in people.values())


def apply_sample(body, settings: dict) -> str:
    """The sample's own method for the product type the run takes (the run default, since the sample leaves the product
    type blank), and its own crew as the run's default crew (the sample leaves the crew blank), for this run only. Each
    setting's entry is marked with the source "sample" and the key it set, so the result records each as a one-run
    change of the sample's (api.differs_from_default). Returns that product type."""
    if not is_sample(body, settings):
        raise HTTPException(422, "The run is no longer the sample: send it without the sample choice.")
    product_type = settings["run_defaults"]["value"].get("product_type")
    entry = settings["method_by_product"]
    entry["value"] = {**(entry["value"] or {}), product_type: SAMPLE_METHOD}
    entry["source"] = "sample"
    entry["sample_key"] = product_type
    defaults = settings["run_defaults"]
    defaults["value"] = {**(defaults["value"] or {}), "crew": SAMPLE_CREW}
    defaults["source"] = "sample"
    defaults["sample_key"] = "crew"
    return product_type
