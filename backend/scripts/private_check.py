"""The private check: the same engine, run on the owner's real values, read by path from outside this repo.

Usage:  PRIVATE_CHECK_DIR=/path/to/private/folder python scripts/private_check.py

The folder holds ``cases.json`` and the wire lists it names. Nothing from it is ever committed. The output names each
case and says pass or fail; on a failure it shows the gap, never the private figures themselves.
"""

from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.engine.calc import STAGES, calculate, compute_lines  # noqa: E402
from app.engine.wirelist import parse_text  # noqa: E402
from app.settings_store import seed_settings  # noqa: E402


def main() -> int:
    folder = os.environ.get("PRIVATE_CHECK_DIR")
    if not folder or not (Path(folder) / "cases.json").is_file():
        print("PRIVATE_CHECK_DIR is not set or holds no cases.json: the private check cannot run.")
        return 2
    root = Path(folder)
    spec = json.loads((root / "cases.json").read_text())
    tol_h, tol_c = spec["tolerance_hours"], spec["tolerance_cost"]
    failures = 0
    for number, case in enumerate(spec["cases"], start=1):
        label = f"Case {number}"
        problems: list[str] = []
        settings = copy.deepcopy(seed_settings())
        for key, val in spec.get("settings_override", {}).items():
            settings[key]["value"] = val
        settings["allowance_percent"]["value"] = case["allowance_percent"]
        if "rates" in case:
            settings["rates"]["value"] = case["rates"]
        if "wire_list" in case:
            settings["method_by_product"]["value"][case["product_type"]] = case["method"]
            rows = parse_text((root / case["wire_list"]).read_text())
            run = dict(product_type=case["product_type"], demand=1, plan_year=2026, labeling=case["labeling"],
                       cutting=case["cutting"], estimated_jumpers=case.get("estimated_jumpers"))
            result = calculate(rows, settings, legacy=True, **run)
            stage_minutes, hours, cost = result["minutes_by_stage"], result["total_hours"], result["total_cost"]
            if "corrected" in case:
                problems += check_corrected(case["corrected"], calculate(rows, settings, legacy=False, **run))
        else:
            settings["area_map"]["value"]["custom"] = settings["area_map"]["value"]["formboard"]
            lines = compute_lines(case["drivers"], case["steps"], settings=settings, method="custom",
                                  product_type="standard", labeling="customer_file", cutting="manual",
                                  allowance=case["allowance_percent"] / 100, legacy=True)
            stage_minutes = {s: sum(x["minutes"] for x in lines if x["stage"] == s) for s in STAGES}
            hours, cost = sum(x["minutes"] for x in lines) / 60, None
        for stage, expected in case["expect_stage_minutes"].items():
            if abs(stage_minutes[stage] - expected) > 0.01:
                problems.append(f"{stage} minutes off by {stage_minutes[stage] - expected:+.4f}")
        if abs(hours - case["expect_hours"]) > tol_h:
            problems.append(f"total hours off by {hours - case['expect_hours']:+.5f}")
        if "expect_cost" in case and abs(cost - case["expect_cost"]) > tol_c:
            problems.append(f"cost off by {cost - case['expect_cost']:+.5f}")
        print(f"{label}: {'pass' if not problems else 'FAIL'}")
        for p in problems:
            print(f"  - {p}")
        failures += bool(problems)
    print("Private check:", "all cases pass" if not failures else f"{failures} case(s) failed")
    return 1 if failures else 0


def check_corrected(expect: dict, result: dict) -> list[str]:
    problems = []
    wires = {m["gauge"]: m for m in result["material"] if m["kind"] == "wire"}
    for gauge, ft in expect["wire_ft_before_waste"].items():
        if gauge not in wires or abs(wires[gauge]["route_ft"] - ft) > 1e-6:
            problems.append(f"corrected: wire route for one gauge differs")
    for gauge, ft in expect["wire_ft"].items():
        if gauge not in wires or abs(wires[gauge]["length_ft"] - ft) > 1e-6:
            problems.append(f"corrected: wire length with waste for one gauge differs")
    for gauge in expect.get("no_gauge", []):
        if gauge in wires:
            problems.append("corrected: a gauge the list does not use has a wire line")
    term = [m for m in result["material"] if m["kind"] == "terminal"]
    want = expect["terminal"]
    match = [m for m in term if m["code"] == want["code"]]
    if len(term) != 1 or not match or match[0]["quantity"] != want["quantity"]:
        problems.append("corrected: terminal parts differ (bare ends must draw none)")
    if result["drivers"]["bundles"]["value"] != expect["bundles"]:
        problems.append("corrected: bundle count differs")
    if len(result["ignored_rows"]) != expect["ignored_rows"]:
        problems.append("corrected: blank template rows not listed as expected")
    if not result["legacy_differences"]:
        problems.append("corrected: no differences from legacy listed")
    return problems


if __name__ == "__main__":
    sys.exit(main())
