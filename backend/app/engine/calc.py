"""Stage 2: method table × drivers → labor lines, areas, capacity, ramp-up and material; and one whole run."""

from __future__ import annotations

import math
from collections import OrderedDict

from .drivers import Counted, MissingSetting, ceil, count
from .wirelist import Row

M_PER_FT = 0.3048
STAGES = ("engineering", "assembly", "mounting", "prep_pack")
ENGINEERING = "Engineering"
LEGACY_HOURS_PER_WEEK = 45
CURVES = ("linear", "slow", "quick", "none")
LABELING = ("customer_file", "hand_file", "masking_tape")
CUTTING = ("manual", "automatic")
CREWS = ("learning", "experienced")
MAX_ROW_WARNINGS = 200  # stored with the result; the rest are counted in one line

# The rule behind each difference corrected mode shows against the legacy switch.
RULES = {
    "wires": "Blank template rows are not data: blank rows and rows with no gauge, no devices or Qty 0 are ignored "
             "and listed; a blank Qty counts as 1.",
    "bundles": "Bundles are distinct non-empty groups; blank template rows are not data.",
    "sub_bundles": "A sub-bundle is a branch to one device, any gauge: distinct (group, destination device) pairs, "
                   "or the Sub-bundle column when filled.",
    "jumpers": "Jumpers are the sum of Qty of rows to JUMPER; the estimated count is used only when no row is marked.",
    "elevations": "Elevations come from the Level column, else the estimated count, else the mounting layout.",
    "terminations": "Terminations are wire ends × Qty, bare ends included.",
    "cable_ft": "Engineering minutes per cable foot scale with real route length.",
    "ties": "Tie wraps per sub-bundle: longest route in inches ÷ tie spacing, rounded up.",
    "grounds": "Grounds are rows to GND.",
    "devices": "Devices are distinct device tags, JUMPER and GND left out.",
    "hours_per_week": "Hours per headcount week are the legal maximum for the plan year; the sheets used 45.",
    "percent_lines": "Allowance applies once per line: a percent line uses minutes before allowance.",
    "wire_quantity": "Wire quantity comes from real route length: the sum of Qty × (inside + outside) × (1 + waste), per gauge.",
    "ramp_quick": "Quick ramp-up never exceeds target.",
}



def value(settings: dict, key: str):
    if key not in settings:
        raise MissingSetting(f"The setting {key!r} is missing.")
    return settings[key]["value"]


def legal_max_hours(settings: dict, plan_year: int) -> float:
    table = {int(k): v for k, v in value(settings, "legal_max_hours").items()}
    years = sorted(table)
    year = min(max(plan_year, years[0]), years[-1])
    return table[year]


def hours_per_week(settings: dict, area: str, plan_year: int, legacy: bool) -> tuple[float, str]:
    if legacy:
        return LEGACY_HOURS_PER_WEEK, "legacy: the sheets' 45 h week"
    set_value = value(settings, "hours_per_week").get(area)
    if set_value is not None:
        return set_value, "entered"
    return legal_max_hours(settings, plan_year), f"legal maximum for {plan_year}"


def ceil1(x: float) -> float:
    """Round up to one decimal (headcount needed)."""
    return math.ceil(round(x * 10, 9)) / 10


def efficiency(curve: str, week: int, target: float, weeks: int, legacy: bool = False) -> float:
    """Efficiency (0..1) in ramp week ``week`` of ``weeks``; target ``target`` (0..1)."""
    if curve not in CURVES:
        raise MissingSetting(f"Unknown ramp curve {curve!r}.")
    if curve == "none" or week > weeks:
        return target
    linear = target * week / weeks
    if curve == "linear":
        return linear
    if curve == "slow":
        return linear ** 2
    quick = linear * (2 - linear)
    return quick if legacy else min(quick, target)


def _step_minutes(step: dict, settings: dict, product_type: str, labeling: str, cutting: str) -> float:
    m = step.get("minutes")
    if isinstance(m, (int, float)):
        return float(m)
    if isinstance(m, dict):
        v = m.get(product_type)
        if v is None:
            names = value(settings, "product_types")
            raise MissingSetting(f"{step['name']} minutes for {names.get(product_type, product_type)} are not set.")
        return float(v)
    if m == "labeling":
        return float(value(settings, "labeling_methods")[labeling])
    if m == "cutting":
        return float(value(settings, "cutting_methods")[cutting])
    if isinstance(m, str):
        v = value(settings, m)
        if v is None:
            raise MissingSetting(f"{settings[m]['name']} is not set.")
        return float(v)
    raise MissingSetting(f"{step['name']} minutes are not set.")


def crew_pace(settings: dict, method: str, crew: str, steps: list[dict]) -> tuple[float | None, set[str]]:
    """The experienced crew's pace (a fraction of the table minutes) and the steps it applies to, or (None, empty)
    for the learning crew, whose minutes are the table's own."""
    if crew not in CREWS:
        raise MissingSetting(f"Unknown crew {crew!r}.")
    if crew == "learning":
        return None, set()
    percent = value(settings, "experienced_crew_percent")
    if percent is None or not 0 < percent <= 100:
        raise MissingSetting("Experienced crew pace must be more than 0 % and at most 100 %.")
    ids = set((value(settings, "experienced_crew_steps") or {}).get(method) or [])
    known = {step["id"] for step in steps if step.get("kind") != "percent"}
    unknown = sorted(ids - known)
    if unknown:
        raise MissingSetting(f"The setting Steps with a learning cushion names a step the method table does not have as a "
                             f"per-count line: "
                             f"{', '.join(unknown)}.")
    return percent / 100, ids


def compute_lines(drivers: dict[str, float], steps: list[dict], *, settings: dict, method: str, product_type: str,
                  labeling: str, cutting: str, allowance: float, legacy: bool, crew: str = "learning",
                  job_units: float = 1) -> list[dict]:
    """Every labor line: count × minutes per occurrence × (1 + allowance). ``allowance`` is a fraction.

    An experienced crew works the steps that carry the learning cushion at its pace (count × minutes × pace).
    Engineering is done once per job: its lines are the job's minutes divided by the units in the job."""
    if job_units is None or job_units < 1 or job_units != int(job_units):
        raise MissingSetting("Units in this job must be a whole number, 1 or more.")
    pace, paced = crew_pace(settings, method, crew, steps)
    area_map = value(settings, "area_map")[method]
    lines: list[dict] = []
    for step in steps:
        if step.get("enabled") is False:
            continue
        if "applies_to" in step and product_type not in step["applies_to"]:
            continue
        if "enabled_by" in step and not value(settings, step["enabled_by"]):
            continue
        stage = step["stage"]
        if stage not in STAGES:
            raise MissingSetting(f"{step['name']}: unknown stage {stage!r}.")
        line = {"step_id": step["id"], "step": step["name"], "stage": stage, "area": area_map[stage],
                "source": step.get("source", "table")}
        if step.get("kind") == "percent":
            line.update(kind="percent", percent=float(step["percent"]), base=list(step["base"]), driver="percent")
        else:
            driver = step["driver"]
            if driver not in drivers:
                raise MissingSetting(f"{step['name']}: no driver {driver!r}.")
            mpo = _step_minutes(step, settings, product_type, labeling, cutting)
            std = float(drivers[driver]) * mpo
            line.update(kind="per_driver", driver=driver, count=float(drivers[driver]), minutes_per_occurrence=mpo)
            if pace is not None and step["id"] in paced:
                line["crew_percent"] = pace * 100
                std = std * pace
            if stage == "engineering":
                std = std / job_units
            line["standard_minutes"] = std
            line["minutes"] = line["standard_minutes"] * (1 + allowance)
        lines.append(line)

    for stage in STAGES:  # percent lines, stage by stage, so a base from an earlier stage is already whole
        for line in lines:
            if line["stage"] != stage or line["kind"] != "percent":
                continue
            base_std = base_allowed = 0.0
            for b in line["base"]:
                if STAGES.index(b) > STAGES.index(stage):
                    raise MissingSetting(f"{line['step']}: its base {b} comes after it.")
                for other in lines:
                    if other["stage"] != b or "minutes" not in other:
                        continue
                    if b == stage and other["kind"] == "percent":
                        continue
                    base_std += other["standard_minutes"]
                    base_allowed += other["minutes"]
            base = base_allowed if legacy else base_std
            line["count"] = base
            line["minutes_per_occurrence"] = line["percent"] / 100
            line["standard_minutes"] = base * line["percent"] / 100
            line["minutes"] = line["standard_minutes"] * (1 + allowance)
    for line in lines:
        line["hours"] = line["minutes"] / 60
        if line["stage"] == "engineering":
            line["one_time"] = True
            line["job_minutes"] = line["minutes"] * job_units
    return lines


def _wire_lines(counted: Counted, settings: dict, product_type: str, legacy: bool, warnings: list[dict]) -> list[dict]:
    master = {str(w["gauge"]).upper(): w for w in value(settings, "wire_master")}
    waste_table = value(settings, "wire_waste_percent")
    waste = waste_table.get(product_type)
    if waste is None and not legacy:
        raise MissingSetting("Wire waste for this product type is not set.")
    source = counted.legacy_cable_basis_by_gauge if legacy else counted.route_ft_by_gauge
    out = []
    for gauge in sorted(source, key=lambda g: (len(g), g)):
        route_ft = source[gauge]
        w = 0.0 if legacy else float(waste)
        length_ft = route_ft * (1 + w / 100)
        part = master.get(gauge.upper())
        rows = counted.gauge_rows.get(gauge, [])
        if part is None:
            for r in rows:
                warnings.append({"row": r, "message": f"Gauge {gauge} AWG is not in the wire master."})
            unit, qty, name, cpu = "ft", length_ft, f"Wire, {gauge} AWG (not in the wire master)", None
        else:
            unit = part["unit"]
            qty = length_ft * M_PER_FT if unit == "m" else length_ft
            name, cpu = part["part"], part.get("cost_per_unit")
        out.append({"kind": "wire", "item": name, "gauge": gauge, "unit": unit, "quantity": qty,
                    "route_ft": route_ft, "length_ft": length_ft, "waste_percent": w, "cost_per_unit": cpu,
                    "source": "derived" if not legacy else "derived (legacy)",
                    "note": "" if not legacy else "legacy: distinct route lengths read as inches, issued as feet"})
    return out


def material(counted: Counted, ties: float, settings: dict, product_type: str, legacy: bool,
             warnings: list[dict]) -> list[dict]:
    lines = _wire_lines(counted, settings, product_type, legacy, warnings)
    lookup = {t["code"].upper(): t for t in value(settings, "terminal_lookup")}
    spare = value(settings, "spare_terminals")
    for code in sorted(counted.terminal_ends):
        ends = counted.terminal_ends[code]
        part = lookup.get(code.upper())
        if part is None:
            for r in counted.terminal_rows.get(code, []):
                warnings.append({"row": r, "message": f"Terminal code {code} is not in the terminal lookup."})
        lines.append({"kind": "terminal", "item": part["part"] if part else f"Terminal {code} (not in the lookup)",
                      "code": code, "unit": part["unit"] if part else "pc", "quantity": ends + spare,
                      "ends": ends, "spare": spare, "waste_percent": 0,
                      "cost_per_unit": part.get("cost_per_unit") if part else None, "source": "derived"})
    tie_waste = value(settings, "tie_waste_percent")
    split = value(settings, "tie_split_percent")
    parts = {t["size"]: t for t in value(settings, "tie_wraps")}
    total = ties * (1 + tie_waste / 100)
    for size in ("medium", "small", "long"):
        part = parts.get(size, {"part": f"Tie wrap, {size}", "unit": "pc"})
        lines.append({"kind": "tie", "item": part["part"], "size": size, "unit": part["unit"],
                      "quantity": ceil(total * split[size] / 100), "waste_percent": tie_waste,
                      "ties": ties, "split_percent": split[size],
                      "cost_per_unit": part.get("cost_per_unit"), "source": "derived"})
    for c in value(settings, "consumables"):
        lines.append({"kind": "consumable", "item": c["item"], "unit": c["unit"], "quantity": c["quantity_per_unit"],
                      "waste_percent": 0, "cost_per_unit": c.get("cost_per_unit"), "source": "default"})
    return lines


def _areas(lines: list[dict]) -> "OrderedDict[str, float]":
    areas: OrderedDict[str, float] = OrderedDict()
    for line in lines:
        areas[line["area"]] = areas.get(line["area"], 0.0) + line["minutes"]
    return areas


def capacity(lines: list[dict], settings: dict, *, demand: float, plan_year: int, headcount: dict,
             legacy: bool) -> tuple[list[dict], list[dict], str | None]:
    target = value(settings, "target_efficiency_percent") / 100
    weeks = int(value(settings, "ramp_weeks"))
    curve = value(settings, "ramp_curve")
    rates = value(settings, "rates")
    areas = []
    for area, minutes in _areas(lines).items():
        hpw, hpw_source = hours_per_week(settings, area, plan_year, legacy)
        hours = minutes / 60
        eff = 1.0 if area == ENGINEERING else target
        h_eff = hours / eff
        people = headcount.get(area)
        row = {"area": area, "minutes": minutes, "standard_hours": hours, "efficiency": eff,
               "hours_per_unit": h_eff, "hours_per_week": hpw, "hours_per_week_source": hpw_source,
               "headcount": people,
               "headcount_needed": ceil1(demand * h_eff / hpw) if h_eff else 0.0,
               "rate": rates.get(area), "cost": hours * rates[area] if rates.get(area) is not None else None}
        if people is not None and h_eff:
            row["units_per_week"] = people * hpw / h_eff
            row["units_per_hour"] = people / h_eff
        else:
            row["units_per_week"] = row["units_per_hour"] = None
        areas.append(row)
    staffed = [a for a in areas if a["units_per_week"] is not None]
    limit = min(staffed, key=lambda a: a["units_per_week"])["area"] if staffed else None
    ramp = []
    for week in range(1, weeks + 1):
        e = efficiency(curve, week, target, weeks, legacy)
        row = {"week": week, "efficiency": e, "areas": {}}
        for a in areas:
            eff_w = 1.0 if a["area"] == ENGINEERING else e
            h = a["standard_hours"] / eff_w
            people = a["headcount"]
            row["areas"][a["area"]] = {
                "hours_per_unit": h,
                "units_per_week": people * a["hours_per_week"] / h if people is not None and h else None,
                "headcount_needed": ceil1(demand * h / a["hours_per_week"]) if h else 0.0}
        ramp.append(row)
    return areas, ramp, limit


def ramp_table(target_percent: float, weeks: int, legacy: bool = False) -> list[dict]:
    t = target_percent / 100
    return [{"week": n, **{c: efficiency(c, n, t, weeks, legacy) for c in CURVES}} for n in range(1, weeks + 1)]


def calculate(rows: list[Row], settings: dict, *, product_type: str, demand: float, plan_year: int,
              labeling: str, cutting: str, headcount: dict | None = None, estimated_elevations: float | None = None,
              estimated_jumpers: float | None = None, legacy: bool | None = None,
              compare_legacy: bool = True, crew: str = "learning", job_units: float = 1) -> dict:
    """One whole run. Raises MissingSetting naming any blank required value."""
    headcount = headcount or {}
    names = value(settings, "product_types")
    if product_type not in names:
        raise MissingSetting(f"Unknown product type {product_type!r}.")
    if labeling not in LABELING:
        raise MissingSetting(f"Unknown labeling method {labeling!r}.")
    if cutting not in CUTTING:
        raise MissingSetting(f"Unknown cutting method {cutting!r}.")
    if demand is None or demand <= 0:
        raise MissingSetting("Demand (units per week) is not set.")
    if plan_year is None:
        raise MissingSetting("Plan year is not set.")
    legacy = bool(value(settings, "legacy")) if legacy is None else legacy
    method = value(settings, "method_by_product").get(product_type)
    if method is None:
        raise MissingSetting(f"Method per product type for {names[product_type]} is not set.", "method-not-set")
    allowance_percent = value(settings, "allowance_percent")
    if allowance_percent is None:
        raise MissingSetting("Allowance (PF&D) is not set.")
    counted = count(rows, method=method, product_type=product_type, tie_spacing_in=value(settings, "tie_spacing_in"),
                    layout_elevations=value(settings, "mounting_layout_elevations"),
                    estimated_elevations=estimated_elevations, estimated_jumpers=estimated_jumpers, legacy=legacy)
    if not any(True for _ in rows) or counted.drivers["wires"].value == 0:
        raise MissingSetting("The wire list has no wires to count.")
    steps = value(settings, "methods")[method]["steps"]
    warnings = list(counted.warnings)
    if not any(step.get("driver") == "elevations" for step in steps):
        # This method has no elevation line, so a missing elevation source changes nothing.
        warnings = [w for w in warnings if not w["message"].startswith("No elevation source")]
    if method == "formboard" and cutting == "automatic":
        warnings.append({"row": None, "message": "Automatic cutting picked on formboard: its kit-and-cut line stays "
                                                 "manual until a split of kitting from cutting is given."})
    unused = set() if crew == "experienced" else {"experienced_crew_percent"}  # the learning crew uses no pace
    shipped = [e["name"] for key, e in settings.items()
               if e.get("estimate") and e.get("source") != "entered" and key not in unused]
    if shipped:
        warnings.append({"row": None, "message": "Shipped estimates in use, not measured values: "
                                                 + ", ".join(shipped) + "."})
    drivers = {k: d.value for k, d in counted.drivers.items()}
    lines = compute_lines(drivers, steps, settings=settings, method=method, product_type=product_type,
                          labeling=labeling, cutting=cutting, allowance=allowance_percent / 100, legacy=legacy,
                          crew=crew, job_units=job_units)
    rates = value(settings, "rates")
    total_minutes = sum(line["minutes"] for line in lines)
    for line in lines:
        rate = rates.get(line["area"])
        line["rate"] = rate
        line["cost"] = line["hours"] * rate if rate is not None else None
    total_cost = sum(line["cost"] or 0 for line in lines)
    for line in lines:
        line["cost_share"] = (line["cost"] / total_cost) if total_cost and line["cost"] is not None else None
    areas, ramp, limit = capacity(lines, settings, demand=demand, plan_year=plan_year, headcount=headcount,
                                  legacy=legacy)
    mat = material(counted, drivers["ties"], settings, product_type, legacy, warnings)
    for m in mat:
        m["per_week"] = m["quantity"] * demand
        m["cost"] = m["quantity"] * m["cost_per_unit"] if m.get("cost_per_unit") is not None else None
    by_stage = {s: sum(line["minutes"] for line in lines if line["stage"] == s) for s in STAGES}
    result = {
        "mode": "legacy" if legacy else "corrected", "method": method, "product_type": product_type,
        "product_type_name": names.get(product_type, product_type),
        "demand": demand, "plan_year": plan_year, "labeling": labeling, "cutting": cutting,
        "allowance_percent": allowance_percent, "crew": crew, "job_units": job_units,
        "crew_percent": value(settings, "experienced_crew_percent") if crew == "experienced" else None,
        "engineering_job_minutes": sum(line["job_minutes"] for line in lines if line["stage"] == "engineering"),
        "drivers": {k: {"value": d.value, "source": d.source, "note": d.note} for k, d in counted.drivers.items()},
        "lines": lines, "minutes_by_stage": by_stage, "areas": areas, "limit_area": limit, "ramp": ramp,
        "ramp_settings": {"target_percent": value(settings, "target_efficiency_percent"),
                          "weeks": int(value(settings, "ramp_weeks")), "curve": value(settings, "ramp_curve")},
        "area_map": dict(value(settings, "area_map")[method]),
        "material": mat, "total_minutes": total_minutes, "total_hours": total_minutes / 60, "total_cost": total_cost,
        "warnings": first_row_warnings(sorted(warnings, key=lambda w: (w["row"] is None, w["row"] or 0))),
        "ignored_rows": counted.ignored_rows, "legacy_differences": [],
    }
    if not legacy and compare_legacy:
        result["legacy_differences"] = differences_from_legacy(
            result, rows, settings, product_type=product_type, demand=demand, plan_year=plan_year, labeling=labeling,
            cutting=cutting, headcount=headcount, estimated_elevations=estimated_elevations,
            estimated_jumpers=estimated_jumpers, crew=crew, job_units=job_units)
    return result


def first_row_warnings(warnings: list[dict]) -> list[dict]:
    """The sorted warnings with at most MAX_ROW_WARNINGS of those that name a row, then one line counting the rest, then
    every warning that names no row (a few fixed ones). A list with many rows not in the catalogs would otherwise
    store a warning per row."""
    named = [w for w in warnings if w["row"] is not None]
    if len(named) <= MAX_ROW_WARNINGS:
        return warnings
    rest = len(named) - MAX_ROW_WARNINGS
    return named[:MAX_ROW_WARNINGS] + [{"row": None, "message": f"Row warnings not listed: {rest:,}."}] + [
        w for w in warnings if w["row"] is None]


def differences_from_legacy(result: dict, rows: list[Row], settings: dict, **run) -> list[dict]:
    """Each place the legacy rules give another figure, with the corrected rule that causes it."""
    try:
        old = calculate(rows, settings, legacy=True, compare_legacy=False, **run)
    except MissingSetting as exc:
        return [{"item": "legacy run", "legacy": None, "corrected": None, "rule": f"Legacy run not possible: {exc}"}]
    out = []
    for key, d in result["drivers"].items():
        before = old["drivers"][key]["value"]
        if before != d["value"]:
            out.append({"item": f"driver: {key}", "legacy": before, "corrected": d["value"], "rule": RULES.get(key, "")})
    if any(line["kind"] == "percent" for line in result["lines"]) and result["allowance_percent"]:
        new = sum(line["minutes"] for line in result["lines"] if line["kind"] == "percent")
        was = sum(line["minutes"] for line in old["lines"] if line["kind"] == "percent")
        if abs(new - was) > 1e-9:
            out.append({"item": "percent lines, minutes", "legacy": was, "corrected": new,
                        "rule": RULES["percent_lines"]})
    for a in result["areas"]:
        if a["hours_per_week"] != LEGACY_HOURS_PER_WEEK:
            out.append({"item": f"hours per headcount week: {a['area']}", "legacy": LEGACY_HOURS_PER_WEEK,
                        "corrected": a["hours_per_week"], "rule": RULES["hours_per_week"]})
    old_wire = {m["gauge"]: m["length_ft"] for m in old["material"] if m["kind"] == "wire"}
    new_wire = {m["gauge"]: m["length_ft"] for m in result["material"] if m["kind"] == "wire"}
    for gauge in sorted(set(old_wire) | set(new_wire), key=lambda g: (len(g), g)):
        if old_wire.get(gauge) != new_wire.get(gauge):
            out.append({"item": f"wire {gauge} AWG, ft", "legacy": old_wire.get(gauge), "corrected": new_wire.get(gauge),
                        "rule": RULES["wire_quantity"]})
    if value(settings, "ramp_curve") == "quick":
        out.append({"item": "quick ramp-up", "legacy": "uncapped", "corrected": "capped at target",
                    "rule": RULES["ramp_quick"]})
    out.append({"item": "total minutes", "legacy": old["total_minutes"], "corrected": result["total_minutes"],
                "rule": "The sum of the differences above."})
    return out
