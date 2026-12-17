"""Exports are copies of a saved result, already cut to what the asking role may see.

CSV, XLSX and PDF are for people. The JSON hand-off file is for another app; it carries minutes and quantities only,
never a rate or cost, whoever exports it (conventions note section 6).
"""

from __future__ import annotations

import csv
import io

from fpdf import FPDF
from openpyxl import Workbook

from . import APP_VERSION
from .access import strip_costs

EXPORTS = ("csv", "xlsx", "pdf", "json")
FT_PER_M = 1 / 0.3048
STAGE_NAMES = {"engineering": "Engineering", "assembly": "Assembly", "mounting": "Mounting", "prep_pack": "Prep and pack"}


def handoff(view: dict) -> dict:
    """The JSON hand-off file, shape set by the conventions note v1.1, section 6."""
    r = view["result"]
    work = []
    for line in r["lines"]:
        count = line["count"]
        work.append({"area": line["area"], "step": line["step"], "resource": line["area"],
                     "driver": "minutes of " + " + ".join(line["base"]) if line["kind"] == "percent"
                     else line["driver"],
                     "count": count, "minutes_per_unit": (line["minutes"] / count) if count else 0.0,
                     "minutes": line["minutes"], "source": line["source"]})
    material = [{"item": m["item"], "unit": m["unit"], "quantity": m["quantity"],
                 "waste_percent": m.get("waste_percent", 0), "source": m["source"]} for m in r["material"]]
    flags = [f"Row {w['row']}: {w['message']}" if w["row"] is not None else w["message"] for w in r["warnings"]]
    for key, d in r["drivers"].items():
        if d["source"].startswith("estimated") or d["source"] == "mounting layout":
            flags.append(f"{key.replace('_', ' ').capitalize()} is an estimate ({d['source']}).")
    if r["mode"] == "legacy":
        flags.append("Legacy switch on: the old sheets' rules, for the pass-bar check only.")
    if view.get("one_run_changes"):
        flags.append("One-run setting changes: " + ", ".join(sorted(view["one_run_changes"])))
    out = {
        "format_version": 1, "conventions_version": "1.1", "calculator": "panel-harness-calculator",
        "app_version": view.get("app_version", APP_VERSION), "purpose": "crp", "created_at": view["created_at"],
        "settings_version": view["settings_version"],
        "order": {"name": view["name"], "quantity": r["demand"], "unit": "panels per week"},
        "work_lines": work, "material_lines": material, "flags": flags,
    }
    return strip_costs(out)


def _length(m: dict, units: str) -> tuple[float, str]:
    if m["kind"] == "wire" and m["unit"] == "ft" and units == "m":
        return m["quantity"] / FT_PER_M, "m"
    return m["quantity"], m["unit"]


def tables(view: dict, units: str) -> dict[str, list[list]]:
    """The same tables for CSV, XLSX and PDF. A rate or cost column appears only when the view carries one."""
    r = view["result"]
    costs = "total_cost" in r
    summary = [["Field", "Value"], ["Result", f"{view['id']}: {view['name']}"], ["Saved", view["created_at"]],
               ["Run by", view["created_by"]], ["Settings version", view["settings_version"]],
               ["Mode", r["mode"]], ["Method", r["method"]], ["Product type", r["product_type"]],
               ["Demand (panels per week)", r["demand"]], ["Plan year", r["plan_year"]],
               ["Total minutes per panel", r["total_minutes"]], ["Total hours per panel", r["total_hours"]],
               ["Limiting area", r["limit_area"] or "none named (no headcount given)"]]
    if costs:
        summary.append(["Total cost per panel ($)", r["total_cost"]])
    for key, val in sorted(view.get("one_run_changes", {}).items()):
        summary.append([f"One-run change: {key}", str(val)])
    capacity = [["Area", "Minutes per panel", "Hours per panel", "Hours per headcount week", "Headcount",
                 "Panels per week", "Panels per hour", "Headcount needed"] + (["Cost per panel ($)"] if costs else [])]
    for a in r["areas"]:
        capacity.append([a["area"], a["minutes"], a["hours_per_unit"], a["hours_per_week"], a["headcount"],
                         a["units_per_week"], a["units_per_hour"], a["headcount_needed"]]
                        + ([a.get("cost")] if costs else []))
    lines = [["Stage", "Area", "Step", "Driver", "Count", "Minutes per occurrence", "Minutes", "Hours", "Source"]
             + (["Rate ($/h)", "Cost ($)", "Share of cost"] if costs else [])]
    for x in r["lines"]:
        lines.append([STAGE_NAMES[x["stage"]], x["area"], x["step"],
                      "% of " + " + ".join(x["base"]) if x["kind"] == "percent" else x["driver"], x["count"],
                      x["minutes_per_occurrence"], x["minutes"], x["hours"], x["source"]]
                     + ([x.get("rate"), x.get("cost"), x.get("cost_share")] if costs else []))
    material = [["Kind", "Item", "Quantity per panel", "Unit", "Per week", "Waste %", "Source"]
                + (["Cost per unit ($)", "Cost per panel ($)"] if costs else [])]
    for m in r["material"]:
        qty, unit = _length(m, units)
        material.append([m["kind"], m["item"], qty, unit, qty * r["demand"], m.get("waste_percent", 0), m["source"]]
                        + ([m.get("cost_per_unit"), m.get("cost")] if costs else []))
    ramp = [["Week", "Efficiency"] + [f"{a} panels per week" for a in r["ramp"][0]["areas"]] if r["ramp"] else ["Week"]]
    for w in r["ramp"]:
        ramp.append([w["week"], w["efficiency"]] + [v["units_per_week"] for v in w["areas"].values()])
    warnings = [["Row", "Warning"]] + [[w["row"] if w["row"] is not None else "", w["message"]] for w in r["warnings"]]
    differences = [["Item", "Legacy", "Corrected", "Rule"]] + [
        [d["item"], d["legacy"], d["corrected"], d["rule"]] for d in r["legacy_differences"]]
    differ = [["Setting", "Default", "Used", "One run"]] + [
        [d["name"], str(d["default"]), str(d["value"]), "yes" if d["one_run"] else ""]
        for d in view.get("differs_from_default", [])]
    return {"Summary": summary, "Capacity": capacity, "Lines": lines, "Material": material, "Ramp-up": ramp,
            "Warnings": warnings, "Differences from legacy": differences, "Settings changed": differ}


def _csv(view: dict, units: str) -> bytes:
    buf = io.StringIO()
    out = csv.writer(buf)
    for name, rows in tables(view, units).items():
        out.writerow([f"# {name}"])
        out.writerows([_cell(v) for v in row] for row in rows)
        out.writerow([])
    return buf.getvalue().encode()


def _xlsx(view: dict, units: str) -> bytes:
    book = Workbook()
    book.remove(book.active)
    for name, rows in tables(view, units).items():
        sheet = book.create_sheet(name[:31])
        for row in rows:
            sheet.append([_cell(v) for v in row])
    buf = io.BytesIO()
    book.save(buf)
    return buf.getvalue()


def _cell(v):
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v  # never let a text cell start a formula, in the XLSX file or when the CSV is opened
    return v


def _text(v) -> str:
    if isinstance(v, float):
        v = f"{v:,.4f}".rstrip("0").rstrip(".")
    text = "" if v is None else str(v)
    for a, b in (("×", "x"), ("÷", "/"), ("–", "-"), ("—", "-"), ("Σ", "sum "), ("’", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


PDF_CELL_LIMIT = 500  # characters; a whole table setting (method steps, terminal lookup) is taller than a page


def _pdf_cell(v) -> str:
    text = _text(v)
    if len(text) > PDF_CELL_LIMIT:
        return text[:PDF_CELL_LIMIT] + " ... (cut here; the CSV and XLSX exports carry the whole value)"
    return text


def _pdf(view: dict, units: str) -> bytes:
    pdf = FPDF(orientation="landscape", format="Letter")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, _text(f"Panel board harness calculator: {view['name']}"), new_x="LMARGIN", new_y="NEXT")
    for name, rows in tables(view, units).items():
        if len(rows) < 2:
            continue
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, _text(name), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 7)
        with pdf.table(text_align="LEFT", line_height=4) as table:
            for row in rows:
                cells = table.row()
                for v in row:
                    cells.cell(_pdf_cell(v))
        pdf.ln(2)
    return bytes(pdf.output())


def export(kind: str, view: dict, units: str = "ft") -> tuple[bytes, str, str]:
    import json

    if kind == "json":
        return json.dumps(handoff(view), indent=2).encode(), "application/json", "json"
    if kind == "csv":
        return _csv(view, units), "text/csv; charset=utf-8", "csv"
    if kind == "xlsx":
        return _xlsx(view, units), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"
    return _pdf(view, units), "application/pdf", "pdf"
