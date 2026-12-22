"""Stage 1: count the drivers from a wire list, in corrected mode or under the legacy switch."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field

from .wirelist import Row


class MissingSetting(ValueError):
    """A required setting or input is blank; the message names it. Never read as 0. `problem` is a short code the
    page reads in place of the message's words, which come in the page's language."""

    def __init__(self, message: str, problem: str | None = None):
        super().__init__(message)
        self.problem = problem


SPECIAL_DEVICES = ("JUMPER", "GND")
LEGACY_TIE_FACTOR = 0.4125  # ties per inch of distinct route length, as the old sheets count them


@dataclass
class Driver:
    value: float
    source: str  # counted, estimated count, mounting layout, level column, entered, none
    note: str = ""


@dataclass
class Counted:
    drivers: dict[str, Driver]
    warnings: list[dict]  # {"row": int | None, "message": str}
    ignored_rows: list[dict]  # {"row": int, "reason": str}
    route_ft_by_gauge: dict[str, float]  # the sum of Qty × (inside + outside), ft
    gauge_rows: dict[str, list[int]]
    terminal_ends: dict[str, float]  # terminal code → ends to fit (the sum of Qty)
    terminal_rows: dict[str, list[int]]
    legacy_cable_basis_by_gauge: dict[str, float] = field(default_factory=dict)


def ceil(x: float) -> int:
    """Round up, ignoring float noise far below a tie (11 × 12 ÷ 3 must give 44, not 45)."""
    return math.ceil(round(x, 9))


def _is(device: str, special: str) -> bool:
    return device.strip().upper() == special


def _route(row: Row) -> float:
    return (row.route_inside or 0.0) + (row.route_outside or 0.0)


def count(rows: list[Row], *, method: str, product_type: str, tie_spacing_in: dict, layout_elevations: dict,
          estimated_elevations: float | None = None, estimated_jumpers: float | None = None,
          legacy: bool = False) -> Counted:
    warnings: list[dict] = []
    ignored: list[dict] = []
    data: list[tuple[Row, float]] = []  # row and its quantity
    for row in rows:
        if legacy:
            # The sheets counted every row inside the list range, blank template rows included.
            data.append((row, row.qty or 0.0))
            continue
        if row.is_empty():
            last = ignored[-1] if ignored else None
            if last and last["reason"] == "blank row" and last.get("to_row", last["row"]) == row.number - 1:
                last["to_row"] = row.number  # a run of blank rows is listed once
            else:
                ignored.append({"row": row.number, "reason": "blank row"})
        elif not row.gauge:
            ignored.append({"row": row.number, "reason": "no gauge"})
        elif not row.from_device and not row.to_device:
            ignored.append({"row": row.number, "reason": "no devices"})
        elif row.qty is not None and row.qty <= 0:
            ignored.append({"row": row.number, "reason": "Qty is 0"})
        else:
            data.append((row, 1.0 if row.qty is None else row.qty))
    if not legacy:
        for item in ignored:
            if "to_row" in item:
                text = f"Rows {item['row']}–{item['to_row']} ignored as blank template rows."
            else:
                text = f"Row {item['row']} ignored as a blank template row ({item['reason']})."
            warnings.append({"row": item["row"], "message": text})

    route_by_gauge: dict[str, float] = defaultdict(float)
    gauge_rows: dict[str, list[int]] = defaultdict(list)
    terminal_ends: dict[str, float] = defaultdict(float)
    terminal_rows: dict[str, list[int]] = defaultdict(list)
    devices: set[str] = set()
    for row, qty in data:
        if row.gauge:
            route_by_gauge[row.gauge] += qty * _route(row)
            gauge_rows[row.gauge].append(row.number)
        for code in (row.from_terminal, row.to_terminal):
            code = code.strip()
            if code and code.upper() != "BARE":
                terminal_ends[code] += qty
                if row.number not in terminal_rows[code]:
                    terminal_rows[code].append(row.number)
        for device in (row.from_device, row.to_device):
            if device and device.strip().upper() not in SPECIAL_DEVICES:
                devices.add(device.strip())
        if not legacy and row.route_inside is None and row.route_outside is None:
            warnings.append({"row": row.number, "message": "No route length; counted as 0 ft."})

    wires = sum(q for _, q in data)
    jumper_rows = [(r, q) for r, q in data if _is(r.to_device, "JUMPER")]
    grounds = sum(1 for r, _ in data if _is(r.to_device, "GND"))
    d: dict[str, Driver] = {
        "wires": Driver(wires, "counted"),
        "grounds": Driver(grounds, "counted"),
        "devices": Driver(len(devices), "counted"),
        "job": Driver(1, "counted", "once per job"),
        "unit": Driver(1, "counted"),
    }

    if legacy:
        d["bundles"] = Driver(len({r.raw.get("group", "").strip() for r, _ in data}), "counted",
                              "legacy: distinct group cells, blank included")
        d["sub_bundles"] = Driver(sum(1 for r, _ in data if r.gauge), "counted", "legacy: rows with a gauge")
        if estimated_jumpers is not None:
            d["jumpers"] = Driver(estimated_jumpers, "estimated count")
        else:
            d["jumpers"] = Driver(sum(q for _, q in jumper_rows), "counted")
        d["elevations"] = Driver(len({_route(r) for r, _ in data if _route(r) != 0}), "counted",
                                 "legacy: distinct route lengths")
        d["terminations"] = Driver(2 * wires + 1, "counted", "legacy: 2 × wires + 1")
        basis_by_gauge = {g: sum({_route(r) for r, _ in data if r.gauge == g}) * 12
                          for g in {r.gauge for r, _ in data if r.gauge}}
        basis = sum(basis_by_gauge.values())
        d["cable_ft"] = Driver(basis, "counted", "legacy: distinct route lengths per gauge, read as inches")
        d["ties"] = Driver(ceil(LEGACY_TIE_FACTOR * basis), "counted", "legacy: 0.4125 per inch of distinct length")
        return Counted(d, warnings, ignored, dict(route_by_gauge), dict(gauge_rows), dict(terminal_ends),
                       dict(terminal_rows), basis_by_gauge)

    groups: dict[str, list[tuple[Row, float]]] = defaultdict(list)
    for row, qty in data:
        group = row.group
        if not group:
            group = f"{row.from_device}+{row.to_device}"
            warnings.append({"row": row.number, "message": f"No group; grouped as {group}."})
        groups[group].append((row, qty))
    d["bundles"] = Driver(len(groups), "counted")

    subs: dict[tuple[str, str], float] = {}
    for group, members in groups.items():
        for row, _ in members:
            key = ("col", row.sub_bundle) if row.sub_bundle else (group, row.to_device.strip())
            subs[key] = max(subs.get(key, 0.0), _route(row))
    d["sub_bundles"] = Driver(len(subs), "counted")

    if jumper_rows:
        d["jumpers"] = Driver(sum(q for _, q in jumper_rows), "counted")
    elif estimated_jumpers is not None:
        d["jumpers"] = Driver(estimated_jumpers, "estimated count")
    else:
        d["jumpers"] = Driver(0, "counted", "no row is marked JUMPER and no estimate was typed")

    levels = {r.level for r, _ in data if r.level}
    layout = layout_elevations.get(product_type)
    if levels:
        d["elevations"] = Driver(len(levels), "level column")
    elif estimated_elevations is not None:
        d["elevations"] = Driver(estimated_elevations, "estimated count")
    elif layout is not None:
        d["elevations"] = Driver(layout, "mounting layout")
    else:
        d["elevations"] = Driver(0, "none", "no level column, estimate or mounting layout")
        warnings.append({"row": None, "message": "No elevation source: no Level column, no estimated count and no "
                                                 "mounting layout for this product type; elevations counted as 0."})

    d["terminations"] = Driver(sum(2 * q for _, q in data), "counted", "both wire ends, bare ends included")
    d["cable_ft"] = Driver(sum(route_by_gauge.values()), "counted", "the sum of Qty × (inside + outside)")
    spacing = tie_spacing_in.get(method)
    if spacing is None or spacing <= 0:
        raise MissingSetting(f"Tie spacing for {method} is not set.")
    d["ties"] = Driver(sum(ceil(longest * 12 / spacing) for longest in subs.values()), "counted",
                       f"per sub-bundle, longest route ÷ {spacing} in")
    return Counted(d, warnings, ignored, dict(route_by_gauge), dict(gauge_rows), dict(terminal_ends),
                   dict(terminal_rows))
