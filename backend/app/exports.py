"""Exports of a saved result: the PDF report, the workbook, CSV and the JSON hand-off file (conventions note 1.4,
section 6).

An export is a copy of a saved result, never a new calculation, already cut to what the asking role may see. Every
export shows every section: capacity, labor per unit, material per unit and, for PowerUser and Admin, the cost. The
hand-off file carries minutes and quantities only, never a rate or cost, whoever exports it.

The PDF uses report_kit (a cover with one line per answer, sections that each stand alone, then the full tables). The
workbook follows the same order, and its math is live: every formula is the page's math view as a spreadsheet formula
on named cells, so a changed value on its Inputs sheet recalculates every section, its sentences and its tables.
"""

from __future__ import annotations

import csv
import io
import json
import re
import string
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from . import APP_VERSION, mathview, report_kit, words
from .access import DEMO_VISITOR, SOLO, strip_costs
from .settings_store import seed_settings

EXPORTS = ("csv", "xlsx", "pdf", "json")
M_PER_FT = 0.3048
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")

WORDS: dict[str, dict[str, Any]] = {
    "en": {
        "app": "Panel harness calculator", "report": "Report", "summary": "Summary",
        "answers": "What this report answers", "section_of": "Section {n} of {total}", "go_to": "Section {n}, page {page}",
        "conditions": "Conditions", "condition": "Condition", "value": "Value", "marks": "Marks", "answer": "Answer",
        "math": "The math behind it",
        "math_lead": "Each formula names every value and brackets every group, then repeats with this run's numbers.",
        "math_xlsx_lead": "Live formulas on named cells: change a value on the Inputs sheet and every section follows.",
        "appendix": "Appendix: full tables", "appendix_lead": "Every number the sections used, in one place.",
        "defaults": "Filled with defaults", "defaults_lead": "Left blank, so the calculation used these",
        "no_defaults": "Every value was typed; no default was used.",
        "standalone": "Each section stands alone: its question, the conditions it used, its answer and its own math.",
        "standalone_xlsx": "Each sheet stands alone: its question, conditions, answer, chart and live math.",
        "footer": "Made by Manuel Campos for the manufacturing industry · Page {n}",
        "product": "Panel or product", "for": "For: {product}", "no_product": "The run names no panel or product",
        "meta": "{result} · Saved by {by}, {at} · Settings version {version} · {units}",
        "meta_solo": "{result} · Run on this computer, {at} · Settings version {version} · {units}",
        "solo_by": "Run on this computer",
        "meta_demo": "{result} · Run on the public demo, {at} · Settings version {version} · {units}",
        "demo_by": "Run on the public demo",
        "units_us": "Wire in feet", "units_metric": "Wire in meters",
        "default": "default", "estimate": "estimate", "legacy": "legacy rules",
        # capacity
        "capacity": "Capacity",
        "q_capacity": "How many units a week can each area build with the people entered, which area limits the "
                      "output, and how many people does a demand of {demand} need?",
        "area_line": "{area}: {units} {unit} · {hours} · {people}",
        "no_limit_label": "People needed for the demand, most of any area", "people_unit": "people",
        "tile_area": "{unit} · {hours} · {people}",
        "chart_areas": "Units a week, by area", "chart_areas_caption":
            "With the people entered. The limiting area, the one with the fewest units a week, is in blue.",
        "area_axis": "Area", "units_axis": "Units a week",
        "chart_ramp": "Ramp-up, {area}", "chart_ramp_caption":
            "Units a week while the area climbs to its target efficiency, week by week, on the {curve} curve. Shown for "
            "the area that limited the run as saved; with other inputs another area may limit.",
        "week_axis": "Week", "week": "Week {n}",
        "c_product": "Product type", "c_method": "Method", "c_demand": "Demand", "c_year": "Plan year",
        "c_people": "People, {area}", "c_hours": "Hours per person-week, {area}", "c_target": "Target efficiency",
        "c_ramp": "Ramp-up", "ramp_value": "{weeks} weeks, {curve}",
        "demand_value": "{v} units a week", "demand_one": "{v} unit a week",
        "people_value": "{v}", "hours_value": "{v} h",
        # labor
        "labor": "Labor per unit",
        "q_labor": "How many minutes does one unit take, area by area and stage by stage?",
        "labor_label": "Minutes per unit, all areas", "labor_unit": "min per unit",
        "labor_line": "That is {hours} h per unit.", "labor_area_line": "{area}: {minutes} min",
        "chart_split": "Minutes per unit, by area", "chart_split_caption": "Each area's share of one unit's minutes.",
        "chart_stages": "Minutes per unit, by stage", "chart_stages_caption": "Allowance included.",
        "stage_axis": "Stage", "minutes_axis": "Minutes",
        "c_allowance": "Allowance", "c_labeling": "Labeling method", "c_cutting": "Cutting method",
        "c_crew": "Crew", "c_crew_pace": "Experienced crew pace", "c_job_units": "Units in this job",
        "crew_pace_value": "{v} % of the table minutes",
        "one_time": "{step} (once per job)", "paced": "{step} (experienced crew, {v} %)",
        "c_count": "{driver}", "c_mode": "Rules",
        # material
        "material": "Material per unit",
        "q_material": "What wire, terminals and tie wraps does one unit use, and how much wire does a demand of "
                      "{demand} need?",
        "material_label": "Wire per unit, all gauges", "material_unit_ft": "ft per unit", "material_unit_m": "m per unit",
        "gauge_line": "{gauge} AWG: {length} {u} per unit, {week} {u} a week",
        "parts_line": "Terminals: {terminals} pc; tie wraps: {ties} pc.",
        "tile_gauge": "{week} {u} a week", "tile_terminals": "Terminals", "tile_ties": "Tie wraps",
        "tile_terminals_detail": "{types} types, spares included", "tile_ties_detail": "Waste included",
        "chart_wire": "Wire per unit, by gauge", "chart_wire_caption": "Route length plus wire waste and service loop.",
        "gauge_axis": "Gauge", "wire_axis": "Wire ({u})",
        "c_wire_waste": "Wire waste and service loop", "c_tie_spacing": "Tie spacing", "c_tie_waste": "Tie waste",
        "c_spare": "Spare terminals per type", "percent_value": "{v} %", "inches_value": "{v} in", "pc_value": "{v} pc",
        # cost
        "cost": "Cost per unit",
        "q_cost": "What does one unit cost in labor and material, at the rates and prices in the settings?",
        "cost_label": "Cost per unit", "cost_line": "Labor {labor}; material {material}.",
        "chart_cost": "Cost per unit, labor and material",
        "chart_cost_caption": "Rates and prices from the settings. The parts are rounded so they add up to the cost "
                              "per unit.",
        "labor_part": "Labor", "material_part": "Material", "c_rate": "Labor rate, {area}", "rate_value": "{v} per h",
        "cover_capacity": "Limited by {area}; {people} there",
        "cover_capacity_none": "No headcount entered, so no area is named as the limit",
        "cover_labor": "{hours} h per unit", "cover_material": "Terminals {terminals} pc; tie wraps {ties} pc",
        "cover_cost": "Labor {labor}; material {material}",
        # tables
        "item": "Item", "unit": "Unit", "note": "Note",
        "row": "Row", "message": "Message", "none": "None", "setting": "Setting", "default_value": "Default",
        "used": "Used", "one_run": "this run only",
        "sample_own": "the sample's own, this run only", "legacy_value": "Legacy", "corrected_value": "Corrected",
        "rule": "Rule", "percent_of": "% of {base}",
        "kinds": {"wire": "Wire", "terminal": "Terminal", "tie": "Tie wrap", "consumable": "Consumable"},
        # workbook
        "inputs_sheet": "Inputs", "inputs_lead": "The named cells every formula starts from.",
        "name": "Name", "code": "Code", "from": "From", "formula": "Formula", "numbers": "With this run's numbers",
        "detail": "Detail", "go_to_sheet": "Go to",
        "source_input": "Typed on the Calculate screen", "source_default": "Left blank: Defaults for a run", "source_setting": "Setting", "source_list": "Counted from the wire list",
        "source_other": "Calculation",
        "result": "Saved result", "by": "Saved by", "at": "Saved at", "settings": "Settings version",
        "changes": "One-run changes", "differences": "Settings that differ from the defaults",
    },
    "es": {
        "app": "Calculadora de arneses de tablero", "report": "Reporte", "summary": "Resumen",
        "answers": "Lo que responde este reporte", "section_of": "Sección {n} de {total}",
        "go_to": "Sección {n}, página {page}", "conditions": "Condiciones", "condition": "Condición", "value": "Valor",
        "marks": "Marcas", "answer": "Respuesta", "math": "El cálculo detrás",
        "math_lead": "Cada fórmula nombra cada valor y encierra cada grupo, y luego se repite con los números de esta "
                     "corrida.",
        "math_xlsx_lead": "Fórmulas vivas sobre celdas con nombre: cambie un valor en la hoja Entradas y cada sección "
                          "lo sigue.",
        "appendix": "Apéndice: tablas completas", "appendix_lead": "Cada número que usaron las secciones, en un solo lugar.",
        "defaults": "Con valores por defecto",
        "defaults_lead": "Quedaron en blanco, así que el cálculo usó estos",
        "no_defaults": "Cada valor se escribió; no se usó ningún valor por defecto.",
        "standalone": "Cada sección se sostiene sola: su pregunta, las condiciones que usó, su respuesta y su propio "
                      "cálculo.",
        "standalone_xlsx": "Cada hoja se sostiene sola: su pregunta, condiciones, respuesta, gráfica y cálculo vivo.",
        "footer": "Hecho por Manuel Campos para la industria manufacturera · Página {n}",
        "product": "Tablero o producto", "for": "Para: {product}",
        "no_product": "La corrida no nombra tablero ni producto",
        "meta": "{result} · Guardado por {by}, {at} · Versión de ajustes {version} · {units}",
        "meta_solo": "{result} · calculado en esta computadora, {at} · Versión de ajustes {version} · {units}",
        "solo_by": "calculado en esta computadora",
        "meta_demo": "{result} · calculado en la demostración pública, {at} · Versión de ajustes {version} · {units}",
        "demo_by": "calculado en la demostración pública",
        "units_us": "Cable en pies", "units_metric": "Cable en metros",
        "default": "por defecto", "estimate": "estimado", "legacy": "reglas anteriores",
        "capacity": "Capacidad",
        "q_capacity": "¿Cuántas unidades por semana puede hacer cada área con las personas indicadas, qué área limita "
                      "la producción y cuántas personas necesita una demanda de {demand}?",
        "area_line": "{area}: {units} {unit} · {hours} · {people}",
        "no_limit_label": "Personas necesarias para la demanda, lo más de cualquier área", "people_unit": "personas",
        "tile_area": "{unit} · {hours} · {people}",
        "chart_areas": "Unidades por semana, por área", "chart_areas_caption":
            "Con las personas indicadas. El área que limita, la de menos unidades por semana, va en azul.",
        "area_axis": "Área", "units_axis": "Unidades por semana",
        "chart_ramp": "Arranque, {area}", "chart_ramp_caption":
            "Unidades por semana mientras el área sube a su eficiencia meta, semana a semana, con la curva {curve}. Se "
            "muestra para el área que limitaba la corrida al guardarla; con otras entradas puede limitar otra área.",
        "week_axis": "Semana", "week": "Semana {n}",
        "c_product": "Tipo de producto", "c_method": "Método", "c_demand": "Demanda", "c_year": "Año del plan",
        "c_people": "Personas, {area}", "c_hours": "Horas por persona a la semana, {area}",
        "c_target": "Eficiencia meta", "c_ramp": "Arranque", "ramp_value": "{weeks} semanas, {curve}",
        "demand_value": "{v} unidades por semana", "demand_one": "{v} unidad por semana",
        "people_value": "{v}", "hours_value": "{v} h",
        "labor": "Mano de obra por unidad",
        "q_labor": "¿Cuántos minutos lleva una unidad, área por área y etapa por etapa?",
        "labor_label": "Minutos por unidad, todas las áreas", "labor_unit": "min por unidad",
        "labor_line": "Son {hours} h por unidad.", "labor_area_line": "{area}: {minutes} min",
        "chart_split": "Minutos por unidad, por área", "chart_split_caption": "La parte de cada área en los minutos de "
                                                                              "una unidad.",
        "chart_stages": "Minutos por unidad, por etapa", "chart_stages_caption": "Con la tolerancia incluida.",
        "stage_axis": "Etapa", "minutes_axis": "Minutos",
        "c_allowance": "Tolerancia", "c_labeling": "Método de etiquetado", "c_cutting": "Método de corte",
        "c_crew": "Cuadrilla", "c_crew_pace": "Ritmo de la cuadrilla con experiencia",
        "c_job_units": "Unidades en este trabajo",
        "crew_pace_value": "{v} % de los minutos de la tabla",
        "one_time": "{step} (una vez por trabajo)", "paced": "{step} (cuadrilla con experiencia, {v} %)",
        "c_count": "{driver}", "c_mode": "Reglas",
        "material": "Material por unidad",
        "q_material": "¿Qué cable, terminales y cinchos usa una unidad, y cuánto cable necesita una demanda de "
                      "{demand}?",
        "material_label": "Cable por unidad, todos los calibres", "material_unit_ft": "ft por unidad",
        "material_unit_m": "m por unidad",
        "gauge_line": "{gauge} AWG: {length} {u} por unidad, {week} {u} a la semana",
        "parts_line": "Terminales: {terminals} pz; cinchos: {ties} pz.",
        "tile_gauge": "{week} {u} a la semana", "tile_terminals": "Terminales", "tile_ties": "Cinchos",
        "tile_terminals_detail": "{types} tipos, con repuestos", "tile_ties_detail": "Con desperdicio",
        "chart_wire": "Cable por unidad, por calibre", "chart_wire_caption": "Largo de ruta más el desperdicio y la "
                                                                            "reserva de cable.",
        "gauge_axis": "Calibre", "wire_axis": "Cable ({u})",
        "c_wire_waste": "Desperdicio y reserva de cable", "c_tie_spacing": "Separación de cinchos",
        "c_tie_waste": "Desperdicio de cinchos", "c_spare": "Terminales de repuesto por tipo",
        "percent_value": "{v} %", "inches_value": "{v} in", "pc_value": "{v} pz",
        "cost": "Costo por unidad",
        "q_cost": "¿Cuánto cuesta una unidad en mano de obra y material, con las tarifas y precios de los ajustes?",
        "cost_label": "Costo por unidad", "cost_line": "Mano de obra {labor}; material {material}.",
        "chart_cost": "Costo por unidad, mano de obra y material",
        "chart_cost_caption": "Tarifas y precios de los ajustes. Las partes se redondean para que sumen el costo "
                              "por unidad.",
        "labor_part": "Mano de obra", "material_part": "Material", "c_rate": "Tarifa de mano de obra, {area}",
        "rate_value": "{v} por h",
        "cover_capacity": "Área que limita: {area}; {people} ahí",
        "cover_capacity_none": "No se indicaron personas, así que ningún área se nombra como límite",
        "cover_labor": "{hours} h por unidad", "cover_material": "Terminales {terminals} pz; cinchos {ties} pz",
        "cover_cost": "Mano de obra {labor}; material {material}",
        "item": "Artículo", "unit": "Unidad", "note": "Nota",
        "row": "Fila", "message": "Mensaje", "none": "Ninguno", "setting": "Ajuste",
        "default_value": "Por defecto", "used": "Usado", "one_run": "solo esta corrida",
        "sample_own": "propio de la muestra, solo esta corrida", "legacy_value": "Anterior",
        "corrected_value": "Corregido", "rule": "Regla", "percent_of": "% de {base}",
        "kinds": {"wire": "Cable", "terminal": "Terminal", "tie": "Cincho", "consumable": "Consumible"},
        "inputs_sheet": "Entradas", "inputs_lead": "Las celdas con nombre de las que parte cada fórmula.",
        "name": "Nombre", "code": "Código", "from": "De", "formula": "Fórmula",
        "numbers": "Con los números de esta corrida", "detail": "Detalle", "go_to_sheet": "Ir a",
        "source_input": "Escrito en la pantalla Calcular",
        "source_default": "En blanco: Valores por defecto para una corrida", "source_setting": "Ajuste",
        "source_list": "Contado de la lista de cables", "source_other": "Cálculo",
        "result": "Resultado guardado", "by": "Guardado por", "at": "Guardado el", "settings": "Versión de ajustes",
        "changes": "Cambios de una corrida", "differences": "Ajustes distintos de los valores por defecto",
    },
}

# The page's own words for what the screen and the reports both show (frontend/src/locales; test_screen_words.py holds
# each equal to its locale entry): a method, a ramp-up curve, the rules, a value that is not set, the list of defaults,
# the ignored rows, and the full tables' titles and columns. The reports print these, so an export says what the
# screen says (the owner's rule, Dec 24). A plural is (one, many), as the page picks it (lib/view.ts pluralOf).
PAGE: dict[str, dict[str, Any]] = {
    "en": {
        "not_set": "not set", "missing": "—",
        "methods": {"customer_file": "Customer file", "hand_file": "Hand-written file", "masking_tape": "Masking tape",
                    "manual": "Manual", "automatic": "Automatic", "formboard": "Formboard harness",
                    "point_to_point": "Point-to-point wiring", "learning": "Learning (table minutes)",
                    "experienced": "Experienced"},
        "curves": {"linear": "linear", "slow": "slow start", "quick": "quick start", "none": "no ramp"},
        "modes": {"corrected": "corrected rules", "legacy": "legacy rules"},
        "defaults_title": "Filled with defaults", "defaults_lead": "left blank, so the calculation used these",
        "people_assigned": ("{n} person assigned", "{n} people assigned"), "demand_label": "Demand, units a week",
        "demand": ("{n} unit a week", "{n} units a week"),
        "answer": {"label": "Units a week, at the limiting area", "unit": ("unit a week", "units a week"),
                   "second": "Limited by {area}: {people} there for {demand}.",
                   "people": ("{n} person needed", "{n} people needed")},
        "side_hours": "{h} h per unit", "route_length": "Route length, all wire",
        "row": "Row {row}", "rows": "Rows {from} to {to}", "ignored": "ignored:",
        "titles": {"capacity": "Capacity by area", "lines": "Work lines", "material": "Material per unit",
                   "drivers": "Counts from the wire list", "ramp": "Ramp-up", "warnings": "Warnings",
                   "changed": "Settings that differ from the defaults", "legacyDiffs": "Where the legacy rules differ"},
        "col": {"area": "Area", "minutes": "Minutes", "hoursPerUnit": "Hours per unit",
                "hoursPerWeek": "Hours per person-week", "people": "People", "unitsWeek": "Units a week",
                "unitsHour": "Units an hour", "needed": "People needed", "cost": "Cost", "stage": "Stage",
                "step": "Step", "driver": "Counted by", "count": "Count", "minPer": "Minutes each", "source": "Source",
                "rate": "Rate per hour", "kind": "Kind", "item": "Item", "perUnit": "Per unit", "unit": "Unit",
                "perWeek": "Per week", "waste": "Waste", "price": "Price per unit", "week": "Week",
                "efficiency": "Efficiency", "unitsIn": "Units a week, {area}"},
    },
    "es": {
        "not_set": "sin fijar", "missing": "—",
        "methods": {"customer_file": "Archivo del cliente", "hand_file": "Archivo hecho a mano",
                    "masking_tape": "Cinta masking", "manual": "Manual", "automatic": "Automático",
                    "formboard": "Arnés en formboard", "point_to_point": "Cableado punto a punto",
                    "learning": "En aprendizaje (minutos de la tabla)", "experienced": "Con experiencia"},
        "curves": {"linear": "lineal", "slow": "inicio lento", "quick": "inicio rápido", "none": "sin arranque"},
        "modes": {"corrected": "reglas corregidas", "legacy": "reglas anteriores"},
        "defaults_title": "Con valores por defecto", "defaults_lead": "quedaron en blanco, así que el cálculo usó estos",
        "people_assigned": ("{n} persona asignada", "{n} personas asignadas"),
        "demand_label": "Demanda, unidades por semana", "demand": ("{n} unidad por semana", "{n} unidades por semana"),
        "answer": {"label": "Unidades por semana, en el área que limita",
                   "unit": ("unidad por semana", "unidades por semana"),
                   "second": "Área que limita: {area}; {people} ahí para {demand}.",
                   "people": ("{n} persona necesaria", "{n} personas necesarias")},
        "side_hours": "{h} h por unidad", "route_length": "Largo de ruta, todo el cable",
        "row": "Fila {row}", "rows": "Filas {from} a {to}", "ignored": "ignorada:",
        "titles": {"capacity": "Capacidad por área", "lines": "Líneas de trabajo", "material": "Material por unidad",
                   "drivers": "Conteos de la lista de cables", "ramp": "Arranque", "warnings": "Advertencias",
                   "changed": "Ajustes distintos de los valores por defecto",
                   "legacyDiffs": "Dónde difieren las reglas anteriores"},
        "col": {"area": "Área", "minutes": "Minutos", "hoursPerUnit": "Horas por unidad",
                "hoursPerWeek": "Horas por persona a la semana", "people": "Personas", "unitsWeek": "Unidades por semana",
                "unitsHour": "Unidades por hora", "needed": "Personas necesarias", "cost": "Costo", "stage": "Etapa",
                "step": "Paso", "driver": "Se cuenta por", "count": "Conteo", "minPer": "Minutos cada uno",
                "source": "Fuente", "rate": "Tarifa por hora", "kind": "Tipo", "item": "Artículo",
                "perUnit": "Por unidad", "unit": "Unidad", "perWeek": "Por semana", "waste": "Desperdicio",
                "price": "Precio por unidad", "week": "Semana", "efficiency": "Eficiencia",
                "unitsIn": "Unidades por semana, {area}"},
    },
}
# The full tables' sheets in the workbook keep their short names: a title the page gives a table ("Material per
# unit") can be a section's sheet name too, and a sheet name is unique.
SHEETS = {"en": {"capacity": "Areas", "lines": "Labor lines", "material": "Material", "drivers": "Counts from the wire list",
                 "ramp": "Ramp-up", "warnings": "Warnings", "changed": "Settings changed", "legacyDiffs": "Legacy differences"},
          "es": {"capacity": "Áreas", "lines": "Líneas de mano de obra", "material": "Material",
                 "drivers": "Conteos de la lista de cables", "ramp": "Arranque", "warnings": "Advertencias",
                 "changed": "Ajustes cambiados", "legacyDiffs": "Diferencias anteriores"}}

ANSWER_CODE = {"capacity": "limit_units", "labor": "total_min", "material": "wire_total", "cost": "unit_cost"}
NUMBER_FORMAT = {"capacity": "#,##0.00", "labor": "#,##0.00", "material": "#,##0.00", "cost": "#,##0.00"}
ESTIMATE_KEYS = {k for k, v in seed_settings().items() if v.get("estimate")}


# ----------------------------------------------------------------------------------------------- shared helpers
def _num(value: float | None, places: int) -> str:
    if value is None:
        return ""
    return f"{mathview.rounded(value, places):,.{places}f}"


def _trimmed(value: float, most: int) -> str:
    """A number as the page's plain() shows it: at most `most` decimals, trailing zeros dropped (lib/units.ts)."""
    text = f"{mathview.rounded(value, most):,.{most}f}"
    return text.rstrip("0").rstrip(".") if most else text


def _shown_places(value: Any) -> int:
    """The decimals a figure shows as people read it (_g): "1,250" none, "2,383.8" one."""
    return _places(_g(value))


def _g(value: Any) -> str:
    """A number as people read it: at most six decimals, trailing zeros dropped."""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        text = f"{mathview.rounded(value, 6):,.6f}".rstrip("0").rstrip(".")
        return text
    return "" if value is None else str(value)


def leaf_changes(name: str, before: Any, after: Any) -> list[tuple[str, Any, Any]]:
    """One row per entry that changed inside a table setting, named by its path (e.g. "Method tables › formboard ›
    buzz_test › minutes"), so a report lists what moved instead of the whole table twice. A list of rows is matched
    by each row's "id" where it has one, else by position; an entry added or removed shows the other side as "-"."""
    if isinstance(before, dict) and isinstance(after, dict):
        out = []
        for key in list(before) + [k for k in after if k not in before]:
            out += leaf_changes(f"{name} › {key}", before.get(key, "-"), after.get(key, "-"))
        return out
    if isinstance(before, list) and isinstance(after, list):
        def keyed(rows):
            if rows and all(isinstance(r, dict) and "id" in r for r in rows):
                return {str(r["id"]): r for r in rows}
            return {str(i + 1): r for i, r in enumerate(rows)}
        return leaf_changes(name, keyed(before), keyed(after))
    if before == after:
        return []
    return [(name, before, after)]


def _js(value: Any) -> Any:
    """A value as the page's JSON.stringify holds it: a whole float is a whole number (1.0 is 1)."""
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e21:
        return int(value)
    if isinstance(value, dict):
        return {k: _js(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_js(v) for v in value]
    return value


def product_types(view: dict) -> dict[str, str]:
    """The product types by key as the screen names them: the settings in use now, where the export route put them
    (the page's Run and Saved screens read the current settings' names), else the shipped ones."""
    names = view.get("product_types")
    return names if isinstance(names, dict) else seed_settings()["product_types"]["value"]


def product_word(key: Any, view: dict, lang: str) -> str:
    """A product type by its key, as the screen names it (ResultDetails `product`): its name in the settings in use,
    a shipped name in Spanish; a key the settings no longer hold as plain words."""
    name = product_types(view).get(str(key))
    if name is None:
        return _plain(str(key))
    return PRODUCTS_ES.get(name, name) if lang == "es" else name


def _product_keys() -> dict[str, str]:
    """The shipped product type keys by their Spanish names (standard → Tablero estándar)."""
    return {k: PRODUCTS_ES.get(v, v) for k, v in seed_settings()["product_types"]["value"].items()}


# The words the page's list of settings that differ prints for a value (frontend lib/settingValueWords.ts valueWord,
# which ResultDetails calls with the entry's last key), so the Spanish reports print the same words. The page's test
# writes every answer its rule gives for the seed file's texts and the shipped vocabularies into
# frontend/tests/fixtures/setting-value-words-es.json, and test_words.py holds this rule to that same file.
# A catalog row's own fields: a part or item reads in the language only when it is a shipped catalog name, even one
# that matches a step or product name; a code, gauge or wire range stays as typed.
CATALOG_FIELDS = {"part", "item", "code", "gauge", "wire_range"}
CATALOG_NAMES = {"part", "item"}
# The page's own words, where they are not the reports' (its run.methods, result.curve and source locale words; its
# size, unit, style and kind words; its count names, "Jobs per unit" among them).
PAGE_METHODS_ES = PAGE["es"]["methods"]
PAGE_METHOD_NAMES = {"Point-to-point wiring": "point_to_point", "Formboard harness": "formboard"}
PAGE_CURVES_ES = PAGE["es"]["curves"]
PAGE_SIZES_ES = {"small": "Chico", "medium": "Mediano", "long": "Largo"}
PAGE_UNITS_ES = {"ft": "ft", "pc": "pz", "roll": "Rollo"}
PAGE_STYLES_ES = {"barrel": "Barril", "stud": "Perno"}
PAGE_KINDS_ES = {"percent": "Porcentaje"}
PAGE_DRIVERS_ES = {key: es[0] for key, (_, es) in mathview.DRIVERS.items()} | {"job": "Trabajos por unidad"}
PAGE_SETTING_REFS = {"labeling": "labeling_methods", "cutting": "cutting_methods",
                     "engineering_per_cable_foot": "engineering_per_cable_foot"}


def _plain(key: str) -> str:
    """A code-style key as plain words ("customer_file" → "Customer file"), else as written (lib/words.ts)."""
    if not re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)+|[a-z][a-z0-9]*", key):
        return key
    text = key.replace("_", " ")
    return text[:1].upper() + text[1:]


def _capital(text: str | None) -> str | None:
    return None if text is None else text[:1].upper() + text[1:]


def _shipped(text: str) -> str | None:
    """A shipped key or name in Spanish, or None when it is not one the app ships (the page's `shipped`)."""
    products = _product_keys()
    if text in products:
        return products[text]
    steps = _step_ids()
    if text in steps:
        return steps[text]
    for table in (PRODUCTS_ES, mathview.AREAS_ES, mathview.STEPS_ES):
        if text in table:
            return table[text]
    method = PAGE_METHODS_ES.get(PAGE_METHOD_NAMES.get(text, text))
    if method is not None:
        return method
    if text in mathview.STAGES:
        return mathview.stage_name(text, "es")
    return PAGE_SIZES_ES.get(text)


def page_value_word(text: str, field: str | None) -> str:
    """A text inside a changed setting, in Spanish, as the page's list prints it (valueWord with the entry's last
    key)."""
    if field in CATALOG_FIELDS:
        return mathview.MATERIALS_ES.get(text, text) if field in CATALOG_NAMES else text
    sources = {re.sub(r"[ ()]+", "_", k).strip("_"): v for k, v in SOURCES_ES.items()}
    setting = PAGE_SETTING_REFS.get(text)
    for word in (_shipped(text), PAGE_DRIVERS_ES.get(text), PAGE_UNITS_ES.get(text), PAGE_STYLES_ES.get(text),
                 PAGE_KINDS_ES.get(text), words.SETTINGS[setting][0] if setting else None,
                 _capital(PAGE_CURVES_ES.get(text)), _capital(sources.get(text))):
        if word is not None:
            return word
    return _plain(text)


def value_word(text: str, lang: str, field: str | None = None) -> str:
    """A text inside a setting's value as the page prints it (lib/settingValueWords.ts valueWord): a catalog field as
    page_value_word says; elsewhere the English page shows a code-style key as plain words, the Spanish page
    page_value_word's word."""
    if lang == "es" or field in CATALOG_FIELDS:
        return page_value_word(text, field) if lang == "es" else text
    return _plain(text)


def key_word(key: str, lang: str) -> str:
    """A field name or key inside a setting's value as the page prints it (lib/settingValueWords.ts keyWord)."""
    if lang != "es":
        return _plain(key)
    return words.FIELDS.get(key) or _shipped(key) or _plain(key)


def _word(value: Any, lang: str, field: str | None = None) -> Any:
    """A changed entry's value as the page's list prints it (ResultDetails `value`): a number as it is (the reports
    print it as the page does, _g); a value that is not set as "not set"; a text as value_word says; true or false,
    a table or a list as the page's JSON. `field` is the last key of the entry's path, as the page's list passes
    it."""
    if isinstance(value, bool) or isinstance(value, (dict, list)):
        return json.dumps(_js(value), ensure_ascii=False, separators=(",", ":"))
    if value is None:
        return PAGE[lang]["not_set"]
    if isinstance(value, str):
        return value_word(value, lang, field)
    return value


def _leaf(path: str) -> str:
    """The last key of a changed entry's path ("Consumables per unit › 1 › item" → "item")."""
    return path.split(" › ")[-1]


def _step_ids() -> dict[str, str]:
    """The shipped method steps' ids by their Spanish names (buzz_test → Prueba de continuidad)."""
    return {step["id"]: mathview.step_name(step["name"], "es")
            for method in seed_settings()["methods"]["value"].values() for step in method["steps"]}


def one_run_mark(d: dict, leaf: str, x: dict) -> str:
    """A changed entry's mark: "this run only" for a one-run change; for the sample's own method (sample.py) only the
    product type it set reads as the sample's, since the site's other entries in the setting are not this run's."""
    if d.get("scope") == "sample":
        return x["sample_own"] if leaf == f'{d["name"]} › {d["sample_key"]}' else ""
    return x["one_run"] if d.get("one_run") else ""


def _path(path: str, lang: str, view: dict | None = None) -> str:
    """A changed entry's path as the page's list prints it (ResultDetails `path`): the setting's name (already in the
    language), then each key after it. The English page shows a key as plain words; the Spanish page shows a shipped
    area or method in Spanish, a product type by its name in the settings in use (product_word), and any other key as
    key_word says. A row id or a key someone wrote stays as the settings hold it."""
    first, *rest = path.split(" › ")
    if lang != "es":
        return " › ".join([_plain(first)] + [_plain(p) for p in rest])
    names = product_types(view or {})

    def part(p: str) -> str:
        area = mathview.area_name(p, "es")
        if area != p:
            return area
        if p in PAGE_METHODS_ES:
            return PAGE_METHODS_ES[p]
        if p in names:
            return product_word(p, view or {}, "es")
        return key_word(p, "es")
    return " › ".join([_plain(first)] + [part(p) for p in rest])


def local_time(stamp: str, tz: str | None) -> str:
    """A saved time as the reader's clock shows it, with its zone, e.g. 2026-12-19 17:03 CST. The page sends the
    reader's time zone; without one (or with one this machine does not know) the machine's own zone is used."""
    moment = datetime.fromisoformat(stamp)
    try:
        zone = ZoneInfo(tz) if tz else None
    except (KeyError, ValueError, OSError):
        zone = None
    local = moment.astimezone(zone) if zone else moment.astimezone()
    return local.strftime("%Y-%m-%d %H:%M %Z").strip()


def _cell(value: Any) -> Any:
    """Text a person typed (a run or item name) is never read as a formula: CSV and workbook text that starts like
    one gets a leading apostrophe (the OWASP advice)."""
    return ("'" + value) if isinstance(value, str) and value.startswith(FORMULA_STARTS) else value


def _places(text: str) -> int:
    """The decimals a number's text shows ("1,000.5" has one)."""
    return len(text.split(".", 1)[1]) if "." in text else 0


def _text_live(form: str, expr: str, places: int | None) -> str:
    """A phrase with one number in it ("{n} people needed") as a workbook text expression: the number shown with
    FIXED, as the report's sentences show theirs."""
    pieces = []
    for literal, name, _spec, _conv in string.Formatter().parse(form):
        if literal:
            pieces.append('"' + literal.replace('"', '""') + '"')
        if name is not None:
            pieces.append(f"FIXED({expr},{places})" if places is not None else f"({expr})")
    return "&".join(pieces) or '""'


def _plural_live(forms: tuple[str, str], expr: str, places: int | None) -> tuple[str, None]:
    """The page's phrase for a number, one or many as it picks them (lib/view.ts pluralOf: 1 is one), as a workbook
    expression, so a recalculated sentence picks the same form the page would."""
    return f"IF(({expr})=1,{_text_live(forms[0], expr, places)},{_text_live(forms[1], expr, places)})", None


def _area(area: str, lang: str) -> str:
    return mathview.area_name(area, lang)


def _step(step: str, lang: str) -> str:
    return mathview.step_name(step, lang)


def _length(feet: float, units: str) -> float:
    return feet * M_PER_FT if units == "metric" else feet


# The counts by the names the page's tables give them (frontend lib/names.ts DRIVERS, which test_words.py holds
# equal): the math's names, but a job reads "Jobs per unit".
PAGE_DRIVERS = {"en": {key: en[0] for key, (en, _) in mathview.DRIVERS.items()} | {"job": "Jobs per unit"},
                "es": PAGE_DRIVERS_ES}


def _driver_label(key: str, lang: str) -> str:
    """A count by the name the page gives it (lib/names.ts driverName): a key it does not know as plain words."""
    return PAGE_DRIVERS[lang].get(key) or _plain(key)


@dataclass
class Num:
    """A table number: its value, the decimals the page shows it with, and, in the workbook, the formula that
    recalculates it from the named cells (when the workbook has them). `trim` marks a number the page shows with
    plain() (at most that many decimals, trailing zeros dropped) rather than with a fixed count; a missing value
    reads as the page shows it, "—". `suffix` is the unit the page puts beside each number of its column (" %"):
    the text carries it, and in the workbook the cell stays a number with the unit in its format."""
    value: float | None
    decimals: int
    formula: str | None = None
    trim: bool = False
    suffix: str = ""

    def text(self) -> str:
        if self.value is None:
            return PAGE["en"]["missing"]
        return (_trimmed(self.value, self.decimals) if self.trim else _num(self.value, self.decimals)) + self.suffix


@dataclass
class Table:
    title: str
    columns: list[str]
    rows: list[list[Any]]
    widths: list[float]
    sheet: str = ""  # a shorter name for its XLSX sheet, when the title is longer than a sheet name may be


def _text(v: Any) -> str:
    if isinstance(v, Num):
        return v.text()
    return _g(v)


# ----------------------------------------------------------------------------------------------- the tables
def tables(view: dict, units: str, lang: str, with_costs: bool) -> list[Table]:
    """The full tables, the same for CSV, XLSX and PDF, with the titles, columns and words the page's own tables use
    (ResultDetails), and its numbers as it shows them. A column whose cells the page shows with a unit ("10 %") shows
    it beside each number too, under the page's own title ("Waste"). A rate or cost column appears only
    for PowerUser and Admin."""
    x, page = WORDS[lang], PAGE[lang]
    col, title, sheet = page["col"], page["titles"], SHEETS[lang]
    r = view["result"]
    lu = "m" if units == "metric" else "ft"
    costs = with_costs and "total_cost" in r
    out: list[Table] = []

    area_rows = []
    for k, a in enumerate(r["areas"], start=1):
        row = [_area(a["area"], lang), Num(a["minutes"], 4, f"area_min_a{k}"), Num(a["hours_per_unit"], 4, f"h_unit_a{k}"),
               Num(a["hours_per_week"], 2, f"hpw_a{k}", trim=True),
               Num(a.get("headcount"), 2, f"people_a{k}" if a.get("headcount") is not None else None, trim=True),
               Num(a.get("units_per_week"), 2, f"units_week_a{k}" if a.get("units_per_week") is not None else None),
               Num(a.get("units_per_hour"), 4, f"units_hour_a{k}" if a.get("units_per_hour") is not None else None),
               Num(a.get("headcount_needed"), 1, f"people_needed_a{k}")]
        if costs:
            row.append(Num(a.get("cost"), 2, f"labor_cost_a_a{k}"))
        area_rows.append(row)
    out.append(Table(title["capacity"], [col["area"], col["minutes"], col["hoursPerUnit"], col["hoursPerWeek"],
                                         col["people"], col["unitsWeek"], col["unitsHour"], col["needed"]]
                     + ([col["cost"]] if costs else []),
                     area_rows, [34, 18, 16, 18, 12, 16, 16, 16] + ([16] if costs else []), sheet["capacity"]))

    line_rows = []
    for n, line in enumerate(r["lines"], start=1):
        if line["kind"] == "percent":
            driver = x["percent_of"].format(base=" + ".join(mathview.stage_name(b, lang) for b in line["base"]))
        else:
            driver = _driver_label(line["driver"], lang)
        step = _step(line["step"], lang)
        if line.get("one_time"):
            step = x["one_time"].format(step=step)
        elif line.get("crew_percent") is not None:
            step = x["paced"].format(step=step, v=_trimmed(line["crew_percent"], 2))
        row = [mathview.stage_name(line["stage"], lang), _area(line["area"], lang), step, driver,
               Num(line["count"], 4, f"drv_{mathview.safe(line['driver'])}" if line["kind"] != "percent" else None,
                   trim=True),
               Num(line["minutes_per_occurrence"], 4, f"mpo_l{n}" if line["kind"] != "percent" else None, trim=True),
               Num(line["minutes"], 4, f"(std_l{n})*((1)+((allowance)/(100)))"), source_name(line["source"], lang)]
        if costs:
            row += [Num(line.get("rate"), 2), Num(line.get("cost"), 4)]
        line_rows.append(row)
    out.append(Table(title["lines"], [col["stage"], col["area"], col["step"], col["driver"], col["count"],
                                      col["minPer"], col["minutes"], col["source"]]
                     + ([col["rate"], col["cost"]] if costs else []),
                     line_rows, [18, 22, 34, 20, 12, 14, 14, 14] + ([12, 12] if costs else []), sheet["lines"]))

    mat_rows = []
    counter = {"wire": 0, "terminal": 0, "tie": 0}
    for n, m in enumerate(r["material"], start=1):
        kind = m["kind"]
        counter[kind] = counter.get(kind, 0) + 1
        k = counter[kind]
        price = m.get("cost_per_unit")
        if kind == "wire" and m["unit"] == "ft":
            qty, unit = _length(m["length_ft"], units), lu
            # A wire price is kept per foot; the page shows it per meter in a metric run (ResultDetails material).
            if price is not None and units == "metric":
                price = price / M_PER_FT
            code = f"wire_m_w{k}" if units == "metric" else f"wire_ft_w{k}"
        elif kind == "wire":
            qty, unit, code = m["quantity"], m["unit"], f"wire_m_w{k}"
        elif kind == "terminal":
            qty, unit, code = m["quantity"], m["unit"], f"term_qty_t{k}"
        elif kind == "tie":
            qty, unit, code = m["quantity"], m["unit"], f"ties_size_z{k}"
        else:
            qty, unit, code = m["quantity"], m["unit"], None
        row = [x["kinds"].get(kind, kind), m["item"], Num(qty, 2 if kind == "wire" else 0, code), unit,
               Num(qty * r["demand"], 2 if kind == "wire" else 0, f"({code})*(demand)" if code else None),
               Num(m.get("waste_percent", 0), 2, trim=True, suffix=" %"), source_name(m["source"], lang)]
        if costs:
            row += [Num(price, 2), Num(m.get("cost"), 4, f"mat_cost_i_m{n}" if m.get("cost") is not None else None)]
        mat_rows.append(row)
    out.append(Table(title["material"], [col["kind"], col["item"], col["perUnit"], col["unit"], col["perWeek"],
                                         col["waste"], col["source"]]
                     + ([col["price"], col["cost"]] if costs else []),
                     # The item takes the narrowest share (its names wrap between words), so the kind, unit, per week
                     # and waste columns hold their longest word whole ("Consumable", "Unidad", "2,103,062.50",
                     # "Desperdicio") on one line of the PDF.
                     mat_rows, [18, 29, 16, 12, 18, 17, 16] + ([14, 14] if costs else []), sheet["material"]))

    def count_row(key: str, d: dict) -> list[Any]:
        if key == "cable_ft" and units == "metric":
            # The page's route length in a metric run is in meters (ResultDetails counts); the named cell stays in feet.
            return [f'{page["route_length"]} (m)', Num(d["value"] * M_PER_FT, 2, f"(drv_cable_ft)*{M_PER_FT}"),
                    source_name(d["source"], lang), d.get("note", "")]
        return [_driver_label(key, lang), Num(d["value"], 2, f"drv_{mathview.safe(key)}", trim=key != "cable_ft"),
                source_name(d["source"], lang), d.get("note", "")]
    counts = [count_row(key, d) for key, d in r["drivers"].items()]
    out.append(Table(title["drivers"], [col["driver"], col["count"], col["source"], x["note"]], counts,
                     [34, 14, 22, 60], sheet["drivers"]))

    if r["ramp"]:
        names = list(r["ramp"][0]["areas"])
        ramp_rows = []
        for w in r["ramp"]:
            ramp_rows.append([w["week"], Num(w["efficiency"] * 100, 2, f"ramp_eff_n{w['week']}", suffix=" %")]
                             + [Num(v["units_per_week"], 2, None) for v in w["areas"].values()])
        out.append(Table(title["ramp"], [col["week"], col["efficiency"]]
                         + [col["unitsIn"].format(area=_area(a, lang)) for a in names], ramp_rows,
                         [10, 16] + [24] * len(names), sheet["ramp"]))

    # Every warning by its row, then every ignored row or run of rows, as the page lists them ("Rows 5 to 9: ignored:
    # blank row"); the column names the row, so a cell holds its number or its run ("5 to 9").
    rows_word = page["rows"].split(" ", 1)[1]
    warn_rows = [["" if w["row"] is None else w["row"], w["message"]] for w in r["warnings"]]
    warn_rows += [[rows_word.format(**{"from": g["row"], "to": g["to_row"]}) if g.get("to_row") else g["row"],
                   f'{page["ignored"]} {g["reason"]}'] for g in r.get("ignored_rows", [])]
    out.append(Table(title["warnings"], [x["row"], x["message"]], warn_rows or [[x["none"], ""]], [12, 150],
                     sheet["warnings"]))

    differ = [[_path(name, lang, view), _g(_word(before, lang, _leaf(name))), _g(_word(after, lang, _leaf(name))),
               one_run_mark(d, name, x)]
              for d in view.get("differs_from_default", [])
              for name, before, after in leaf_changes(d["name"], d["default"], d["value"])] \
        or [[x["none"], "", "", ""]]
    out.append(Table(title["changed"], [x["setting"], x["default_value"], x["used"], ""], differ, [40, 50, 50, 20],
                     sheet["changed"]))

    if r.get("legacy_differences"):
        def legacy_value(v: Any) -> Any:
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                return Num(v, 6, trim=True)
            return _word(v, lang)
        out.append(Table(title["legacyDiffs"], [x["item"], x["legacy_value"], x["corrected_value"], x["rule"]],
                         [[legacy_item(d["item"], lang), legacy_value(d["legacy"]), legacy_value(d["corrected"]),
                           d["rule"]] for d in r["legacy_differences"]], [36, 18, 18, 90], sheet["legacyDiffs"]))
    # The order a harness area plans, as the report's sections: capacity (areas, then the ramp-up), material, labor
    # (the work lines), then the counts both come from; warnings, settings and legacy rules close.
    order = [title["capacity"], title["ramp"], title["material"], title["lines"], title["drivers"]]
    return sorted(out, key=lambda t: order.index(t.title) if t.title in order else len(order))


def legacy_item(item: str, lang: str) -> str:
    """A legacy difference's item as the page prints it (ResultDetails legacyItem): a count's key by its name."""
    return re.sub(r"\b[a-z]+(?:_[a-z]+)+\b", lambda m: _driver_label(m.group(0), lang), item)


# ----------------------------------------------------------------------------------------------- CSV
PRODUCTS_ES = {"Standard panel": "Tablero estándar", "Back panel": "Panel trasero", "Swing door": "Puerta abatible",
               "Side panel": "Panel lateral", "Other": "Otro"}


# Where a figure came from, by the tag the engine writes; the page's locale files name them the same (es.json, source).
SOURCES_ES = {"counted": "contado", "default": "por defecto", "derived": "derivado", "table": "tabla",
              "entered": "capturado", "measured": "medido", "mapped": "asignado", "estimated": "estimado",
              "estimated count": "conteo estimado", "level column": "columna de nivel",
              "mounting layout": "distribución de montaje", "none": "ninguna", "derived (legacy)": "derivado (reglas anteriores)"}


def source_name(tag: str, lang: str) -> str:
    """A source tag in the report's language; a tag the app does not ship stays as written."""
    return SOURCES_ES.get(tag, tag) if lang == "es" else tag


def shown_parts(total: float, total_expr: str | None, parts: list[tuple[float, str | None]],
                places: int = 2) -> list[tuple[float, str | None]]:
    """Parts of a total, shown so they add up to the total as shown: each part is rounded, and the hundredths the
    rounded parts miss go one each to the parts whose rounding moved them furthest the other way (largest remainder).
    The figures are not changed, only what is shown. With every expression given, each part also comes as a workbook
    expression that gives the same with ROUND, so a recalculated sheet reads as the typed report."""
    def rnd(x: float) -> float:
        return mathview.rounded(x, places)
    step = 10 ** -places
    shown = [rnd(p) for p, _ in parts]
    missing = round((rnd(total) - sum(shown)) / step)
    order = sorted(range(len(parts)), key=lambda k: (parts[k][0] - shown[k]) * (1 if missing > 0 else -1),
                   reverse=True)
    for k in order[:abs(missing)]:
        shown[k] = round(shown[k] + step * (1 if missing > 0 else -1), places)
    exprs: list[str | None] = [None] * len(parts)
    if total_expr is not None and len(parts) == 2 and all(e is not None for _, e in parts):
        (a, ae), (b, be) = parts
        r = lambda e: f"ROUND({e},{places})"  # noqa: E731
        gap = f"ROUND({r(total_expr)}-{r(ae)}-{r(be)},{places})"
        ka, kb = f"(({ae})-{r(ae)})", f"(({be})-{r(be)})"
        exprs = [f"{r(ae)}+IF({gap}>0,IF({ka}>={kb},{gap},0),IF({gap}<0,IF({ka}<={kb},{gap},0),0))",
                 f"{r(be)}+IF({gap}>0,IF({ka}>={kb},0,{gap}),IF({gap}<0,IF({ka}<={kb},0,{gap}),0))"]
    return list(zip(shown, exprs, strict=True))


def subject(r: dict, lang: str) -> str:
    """What the numbers are for, as the run names it: the panel or product and its description, or a line saying the
    run names none."""
    x = WORDS[lang]
    named = " · ".join(p for p in (r.get("product") or "", r.get("description") or "") if p)
    return x["for"].format(product=named) if named else x["no_product"]


def ran_on(view: dict) -> str | None:
    """Where a run with no account behind it was made: "solo" (whoever uses this computer) or "demo" (a visitor to the
    public demo), so the reports say that; None for a run saved by an account."""
    return {SOLO.name: "solo", DEMO_VISITOR: "demo"}.get(view.get("created_by"))


def header(view: dict, lang: str, tz: str | None = None) -> list[tuple[str, str]]:
    x = WORDS[lang]
    changes = "; ".join(d["name"] for d in view.get("differs_from_default", []) if d.get("one_run")) or x["none"]
    return [(x["result"], f'{view["id"]}: {view["name"]}'), (x["product"], subject(view["result"], lang)),
            (x["settings"], str(view["settings_version"])),
            (x["changes"], changes), (x["by"], x[f"{ran_on(view)}_by"] if ran_on(view) else view["created_by"]),
            (x["at"], local_time(view["created_at"], tz))]


def to_csv(view: dict, units: str, lang: str, with_costs: bool, tz: str | None = None) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    for label, value in header(view, lang, tz):
        writer.writerow([_cell(label), _cell(value)])
    for t in tables(view, units, lang, with_costs):
        writer.writerow([])
        writer.writerow([_cell(t.title)])
        writer.writerow([_cell(c) for c in t.columns])
        for row in t.rows:
            # Full precision, with the unit the page puts beside it ("10 %"); a missing number as the page shows it.
            writer.writerow([_cell((v.text() if v.value is None else _g(v.value) + v.suffix) if isinstance(v, Num)
                                   else v)
                             for v in row])
    return buffer.getvalue().encode("utf-8-sig")


# ----------------------------------------------------------------------------------------------- the report
def _demand_text(x: dict, demand: float) -> str:
    return (x["demand_one"] if demand == 1 else x["demand_value"]).format(v=_g(demand))


def method_word(key: Any, lang: str) -> str:
    """A method, labeling or cutting method or crew by the page's words (run.methods), else as plain words."""
    return PAGE[lang]["methods"].get(key) or _plain(str(key))


def _plural_of(value: Any) -> int:
    """The plural the page picks (lib/view.ts pluralOf): 1 reads as one, every other number as many."""
    return 0 if value == 1 else 1


def _defaults(view: dict, lang: str) -> list[tuple[str, str]]:
    """Every run input that took a default, with the value it took, in the words of the page's list
    (ResultDetails `defaults`)."""
    x, page = WORDS[lang], PAGE[lang]
    r = view["result"]
    out = []
    names = {"product_type": x["c_product"], "plan_year": x["c_year"], "labeling": x["c_labeling"],
             "cutting": x["c_cutting"], "crew": x["c_crew"], "job_units": x["c_job_units"]}
    for d in r.get("defaults_used", []):
        key, value = d["key"], d["value"]
        if key.startswith("headcount:"):
            out.append((x["c_people"].format(area=_area(key.split(":", 1)[1], lang)),
                        page["people_assigned"][_plural_of(value)].format(n=_trimmed(float(value), 2))))
        elif key == "demand":
            out.append((page["demand_label"], page["demand"][_plural_of(value)].format(n=_trimmed(float(value), 2))))
        elif key == "plan_year":
            out.append((names[key], str(int(value))))
        elif key == "job_units":
            out.append((names[key], _trimmed(float(value), 0)))
        elif key == "product_type":
            out.append((names[key], product_word(value, view, lang)))
        elif key in names:
            out.append((names[key], method_word(value, lang)))
    return out


def _defaulted(r: dict) -> set[str]:
    return {d["key"] for d in r.get("defaults_used", [])}


def _estimates(view: dict) -> set[str]:
    """Settings shipped as estimates and still at their shipped value in this run."""
    changed = {d["key"] for d in view.get("differs_from_default", [])}
    return ESTIMATE_KEYS - changed


def pdf_report(view: dict, lang: str, units: str, with_costs: bool, tz: str | None = None) -> report_kit.Report:
    """The report's content: a cover with one line per answer, then a section for each answer that stands alone
    (capacity, labor per unit, material per unit, and the cost for PowerUser and Admin), then the full tables."""
    K, x = report_kit, WORDS[lang]
    L = K.live
    r = view["result"]
    lu = "m" if units == "metric" else "ft"
    v = mathview.values(r, lang, units, with_costs)
    defaulted = _defaulted(r)
    estimates = _estimates(view)
    tag_default = [x["default"]]
    demand = r["demand"]
    demand_text = _demand_text(x, demand)
    # A condition's figure, in the workbook, goes through FIXED with the decimals its text shows ("1,250", "2.5"),
    # so it reads with the page's thousands separator as the PDF prints it.
    shown = _shown_places
    demand_live = L(x["demand_one"] if demand == 1 else x["demand_value"], v=("demand", shown(demand)))

    def chip(key: str, estimate_key: str | None = None) -> tuple[list[str], bool]:
        tags = list(tag_default) if key in defaulted else []
        warn = bool(estimate_key and estimate_key in estimates)
        if warn:
            tags.append(x["estimate"])
        return tags, warn

    # ---- capacity
    areas = r["areas"]
    ks = {a["area"]: k for k, a in enumerate(areas, start=1)}
    limit = r.get("limit_area")
    cap_conditions = []
    tags, warn = chip("product_type")
    cap_conditions.append(K.Condition(x["c_product"], product_word(r["product_type"], view, lang), tags, warn))
    cap_conditions.append(K.Condition(x["c_method"], method_word(r["method"], lang)))
    tags, warn = chip("demand")
    cap_conditions.append(K.Condition(x["c_demand"], demand_text, tags, warn, live=demand_live))
    tags, warn = chip("plan_year")
    cap_conditions.append(K.Condition(x["c_year"], str(r["plan_year"]), tags, warn))
    for a in areas:
        k = ks[a["area"]]
        if a.get("headcount") is not None:
            tags, warn = chip(f"headcount:{a['area']}")
            cap_conditions.append(K.Condition(x["c_people"].format(area=_area(a["area"], lang)), _g(a["headcount"]),
                                              tags, warn, live=L("{v}", v=(f"people_a{k}", shown(a["headcount"])))))
        cap_conditions.append(K.Condition(x["c_hours"].format(area=_area(a["area"], lang)),
                                          x["hours_value"].format(v=_g(a["hours_per_week"])),
                                          live=L(x["hours_value"], v=(f"hpw_a{k}", shown(a["hours_per_week"])))))
    ramp_settings = r.get("ramp_settings") or {}
    if ramp_settings:
        tags, warn = chip("", "target_efficiency_percent")
        cap_conditions.append(K.Condition(x["c_target"], x["percent_value"].format(v=_g(ramp_settings["target_percent"])),
                                          tags, warn, live=L(x["percent_value"], v=("target", shown(ramp_settings["target_percent"])))))
        tags, warn = chip("", "ramp_weeks")
        curve = PAGE[lang]["curves"].get(ramp_settings["curve"], ramp_settings["curve"])
        cap_conditions.append(K.Condition(x["c_ramp"], x["ramp_value"].format(weeks=ramp_settings["weeks"], curve=curve),
                                          tags, warn))

    def needed_of(area: dict) -> float:
        return v.get(f"people_needed_a{ks[area['area']]}", area["headcount_needed"])

    # The capacity's words are the page's (its answer card and its area tiles): "Limited by Engineering: 0.2 people
    # needed there for 4 units a week.", "29.81 units a week · 0.0335 h per unit · 0.2 people needed".
    page = PAGE[lang]
    answer = page["answer"]

    def people_text(n: float) -> str:
        return answer["people"][_plural_of(n)].format(n=_num(n, 1))

    def unit_text(n: float | None) -> str:
        return answer["unit"][_plural_of(n)]

    def hours_text(h: float) -> str:
        return page["side_hours"].format(h=_num(h, 4))

    demand_places = _places(_trimmed(demand, 2))
    demand_page = page["demand"][_plural_of(demand)].format(n=_trimmed(demand, 2))
    demand_page_live = _plural_live(page["demand"], "demand", demand_places)

    area_lines, area_live = [], []
    for a in areas:
        k = ks[a["area"]]
        if a.get("units_per_week") is None:
            continue
        units_now = v.get(f"units_week_a{k}", a["units_per_week"])
        area_lines.append(x["area_line"].format(area=_area(a["area"], lang), units=_num(units_now, 2),
                                                unit=unit_text(units_now),
                                                hours=hours_text(v.get(f"h_unit_a{k}", a["hours_per_unit"])),
                                                people=people_text(needed_of(a))))
        area_live.append(L(x["area_line"], area=_area(a["area"], lang), units=(f"units_week_a{k}", 2),
                           unit=_plural_live(answer["unit"], f"units_week_a{k}", None),
                           hours=(_text_live(page["side_hours"], f"h_unit_a{k}", 4), None),
                           people=_plural_live(answer["people"], f"people_needed_a{k}", 1)))
    # In the XLSX the limiting area is a formula too: whichever staffed area has the fewest units a week, so a change
    # on the Inputs sheet that moves the limit moves the sentence with it.
    staffed_k = [(a["area"], ks[a["area"]]) for a in areas if a.get("units_per_week") is not None
                 and f"units_week_a{ks[a['area']]}" in v]

    def at_limit(pick) -> str:
        expr = pick(*staffed_k[-1])
        for area_name, k in reversed(staffed_k[:-1]):
            expr = f"IF(units_week_a{k}=limit_units,{pick(area_name, k)},{expr})"
        return expr

    if limit is not None:
        la = next(a for a in areas if a["area"] == limit)
        lk = ks[limit]
        if staffed_k and "limit_units" in v:
            live_area = (at_limit(lambda name, k: '"' + _area(name, lang).replace('"', '""') + '"'), None)
            live_needed = (at_limit(lambda name, k: f"people_needed_a{k}"), 1)
        else:
            live_area, live_needed = _area(limit, lang), (f"people_needed_a{lk}", 1)
        cap_value = v.get("limit_units", la["units_per_week"])
        live_people = _plural_live(answer["people"], *live_needed)
        cap_answer = K.Answer(answer["label"], _num(cap_value, 2), unit_text(cap_value),
                              [answer["second"].format(area=_area(limit, lang), people=people_text(needed_of(la)),
                                                       demand=demand_page)] + area_lines,
                              ticks=(demand, cap_value) if cap_value else None,
                              live_lines=[L(answer["second"], area=live_area, people=live_people,
                                            demand=demand_page_live)] + area_live)
        cap_cover = x["cover_capacity"].format(area=_area(limit, lang), people=people_text(needed_of(la)))
        cap_cover_live = L(x["cover_capacity"], area=live_area, people=live_people)
        cap_cover_value, cap_cover_unit = _num(cap_value, 2), unit_text(cap_value)
    else:
        most = max(areas, key=needed_of)
        cap_answer = K.Answer(x["no_limit_label"], _num(needed_of(most), 1), x["people_unit"],
                              [x["cover_capacity_none"]])
        cap_cover = x["cover_capacity_none"]
        cap_cover_live = None
        cap_cover_value, cap_cover_unit = _num(needed_of(most), 1), x["people_unit"]
    cap_tiles = [K.Tile("users", _area(a["area"], lang),
                        _num(v.get(f"units_week_a{ks[a['area']]}", a["units_per_week"]), 2)
                        if a.get("units_per_week") is not None else _num(needed_of(a), 1),
                        x["tile_area"].format(unit=unit_text(v.get(f"units_week_a{ks[a['area']]}",
                                                                   a["units_per_week"])),
                                              hours=hours_text(v.get(f"h_unit_a{ks[a['area']]}", a["hours_per_unit"])),
                                              people=people_text(needed_of(a))))
                 for a in areas]
    staffed = [a for a in areas if a.get("units_per_week") is not None]
    cap_visuals: list = []
    if staffed:
        cap_visuals.append(K.BarChart(
            x["chart_areas"], x["chart_areas_caption"], [_area(a["area"], lang) for a in staffed],
            [v.get(f"units_week_a{ks[a['area']]}", a["units_per_week"]) for a in staffed],
            [_num(v.get(f"units_week_a{ks[a['area']]}", a["units_per_week"]), 2) for a in staffed],
            next((i for i, a in enumerate(staffed) if a["area"] == limit), None), x["area_axis"], x["units_axis"],
            label_all=True))
    ramp_area = limit or next((a["area"] for a in areas if a["efficiency"] != 1.0), None)
    ramp_rows = [w for w in r.get("ramp", []) if w["areas"].get(ramp_area, {}).get("units_per_week") is not None]
    if ramp_rows and ramp_settings:
        curve = PAGE[lang]["curves"].get(ramp_settings["curve"], ramp_settings["curve"])
        units_by_week = [v.get(f"ramp_units_n{w['week']}", w["areas"][ramp_area]["units_per_week"]) for w in ramp_rows]
        cap_visuals.append(K.BarChart(
            x["chart_ramp"].format(area=_area(ramp_area, lang)), x["chart_ramp_caption"].format(curve=curve),
            [str(w["week"]) for w in ramp_rows], units_by_week, [_num(u, 2) for u in units_by_week], None,
            x["week_axis"], x["units_axis"], label_all=len(ramp_rows) <= 12))

    # ---- labor
    lab_conditions = []
    tags, warn = chip("", "allowance_percent")
    lab_conditions.append(K.Condition(x["c_allowance"], x["percent_value"].format(v=_g(r["allowance_percent"])), tags,
                                      warn, live=L(x["percent_value"], v=("allowance", shown(r["allowance_percent"])))))
    lab_conditions.append(K.Condition(x["c_method"], method_word(r["method"], lang)))
    tags, warn = chip("labeling")
    lab_conditions.append(K.Condition(x["c_labeling"], method_word(r["labeling"], lang), tags, warn))
    tags, warn = chip("cutting")
    lab_conditions.append(K.Condition(x["c_cutting"], method_word(r["cutting"], lang), tags, warn))
    crew = r.get("crew", "learning")
    tags, warn = chip("crew")
    lab_conditions.append(K.Condition(x["c_crew"], method_word(crew, lang), tags, warn))
    if crew == "experienced" and r.get("crew_percent") is not None:
        tags, warn = chip("", "experienced_crew_percent")
        lab_conditions.append(K.Condition(x["c_crew_pace"], x["crew_pace_value"].format(v=_g(r["crew_percent"])), tags,
                                          warn, live=L(x["crew_pace_value"], v=("crew_pace", shown(r["crew_percent"])))))
    tags, warn = chip("job_units")
    lab_conditions.append(K.Condition(x["c_job_units"], _g(r.get("job_units", 1)), tags, warn,
                                      live=L("{v}", v=("job_units", shown(r.get("job_units", 1))))))
    if r["mode"] == "legacy":
        lab_conditions.append(K.Condition(x["c_mode"], PAGE[lang]["modes"]["legacy"], [x["legacy"]], True))
    used_drivers = []
    for line in r["lines"]:
        if line["kind"] != "percent" and line["driver"] not in used_drivers:
            used_drivers.append(line["driver"])
    for key in used_drivers:
        d = r["drivers"].get(key)
        if d is None:
            continue
        est = d["source"] in ("estimated count", "mounting layout")
        lab_conditions.append(K.Condition(_driver_label(key, lang), _g(d["value"]), [x["estimate"]] if est else [], est,
                                          live=L("{v}", v=(f"drv_{mathview.safe(key)}", shown(d["value"])))))
    total_min = v.get("total_min", r["total_minutes"])
    total_h = v.get("total_h", r["total_hours"])
    lab_lines = [x["labor_line"].format(hours=_num(total_h, 4))]
    lab_live = [L(x["labor_line"], hours=("total_h", 4))]
    for a in areas:
        k = ks[a["area"]]
        lab_lines.append(x["labor_area_line"].format(area=_area(a["area"], lang),
                                                     minutes=_num(v.get(f"area_min_a{k}", a["minutes"]), 4)))
        lab_live.append(L(x["labor_area_line"], area=_area(a["area"], lang), minutes=(f"area_min_a{k}", 4)))
    stages = [s for s in mathview.STAGES if r["minutes_by_stage"].get(s)]
    split_colors = [K.CHART_1, K.CHART_2, K.TICK, K.BORDER_STRONG]
    lab_visuals = [
        K.Split(x["chart_split"], x["chart_split_caption"],
                [(_area(a["area"], lang), a["minutes"], f'{_num(shown, 2)} min', split_colors[i % 4])
                 for i, (a, (shown, _e)) in enumerate(zip(areas, shown_parts(
                     total_min, None, [(a["minutes"], None) for a in areas]), strict=True))]),
        K.BarChart(x["chart_stages"], x["chart_stages_caption"], [mathview.stage_name(s, lang) for s in stages],
                   [v.get(f"stage_min_{mathview.STAGE_CODE[s]}", r["minutes_by_stage"][s]) for s in stages],
                   [_num(v.get(f"stage_min_{mathview.STAGE_CODE[s]}", r["minutes_by_stage"][s]), 2) for s in stages],
                   None, x["stage_axis"], x["minutes_axis"], label_all=True),
    ]

    # ---- material
    wires = [m for m in r["material"] if m["kind"] == "wire"]
    terminals = [m for m in r["material"] if m["kind"] == "terminal"]
    ties = [m for m in r["material"] if m["kind"] == "tie"]
    mat_conditions = []
    if wires:
        tags, warn = chip("", "wire_waste_percent")
        mat_conditions.append(K.Condition(x["c_wire_waste"], x["percent_value"].format(v=_g(wires[0]["waste_percent"])),
                                          tags, warn, live=L(x["percent_value"], v=("wire_waste", shown(wires[0]["waste_percent"])))))
    if ties:
        tags, warn = chip("", "tie_waste_percent")
        mat_conditions.append(K.Condition(x["c_tie_waste"], x["percent_value"].format(v=_g(ties[0]["waste_percent"])),
                                          tags, warn, live=L(x["percent_value"], v=("tie_waste", shown(ties[0]["waste_percent"])))))
    if terminals:
        mat_conditions.append(K.Condition(x["c_spare"], _g(terminals[0]["spare"]), live=L("{v}", v=("spare", shown(terminals[0]["spare"])))))
    tags, warn = chip("demand")
    mat_conditions.append(K.Condition(x["c_demand"], demand_text, tags, warn, live=demand_live))

    def wire_len(k: int, m: dict) -> float:
        code = f"wire_m_w{k}" if units == "metric" else f"wire_ft_w{k}"
        return v.get(code, _length(m["length_ft"], units))

    def wire_week(k: int, m: dict) -> float:
        return v.get(f"wire_week_w{k}", wire_len(k, m) * demand)

    wire_total = v.get("wire_total", sum(wire_len(k, m) for k, m in enumerate(wires, start=1)))
    terminal_total = v.get("terms_total", sum(m["quantity"] for m in terminals))
    tie_total = sum(v.get(f"ties_size_z{k}", m["quantity"]) for k, m in enumerate(ties, start=1))
    tie_expr = "+".join(f"ties_size_z{k}" for k in range(1, len(ties) + 1)) or "0"
    gauge_lines = [x["gauge_line"].format(gauge=m["gauge"], length=_num(wire_len(k, m), 2), u=lu,
                                          week=_num(wire_week(k, m), 2)) for k, m in enumerate(wires, start=1)]
    gauge_live = [L(x["gauge_line"], gauge=m["gauge"], u=lu,
                    length=(f"wire_m_w{k}" if units == "metric" else f"wire_ft_w{k}", 2), week=(f"wire_week_w{k}", 2))
                  for k, m in enumerate(wires, start=1)]
    parts_line = x["parts_line"].format(terminals=_g(terminal_total), ties=_g(tie_total))
    parts_live = L(x["parts_line"], terminals=("terms_total", 0), ties=(tie_expr, 0))
    mat_tiles = [K.Tile("plug", f'{m["gauge"]} AWG', f"{_num(wire_len(k, m), 2)} {lu}",
                        x["tile_gauge"].format(week=_num(wire_week(k, m), 2), u=lu))
                 for k, m in enumerate(wires, start=1)]
    mat_tiles.append(K.Tile("package", x["tile_terminals"], f"{_g(terminal_total)} pc" if lang == "en" else
                            f"{_g(terminal_total)} pz", x["tile_terminals_detail"].format(types=len(terminals))))
    mat_tiles.append(K.Tile("package", x["tile_ties"], f"{_g(tie_total)} pc" if lang == "en" else f"{_g(tie_total)} pz",
                            x["tile_ties_detail"]))
    mat_visuals = [K.BarChart(x["chart_wire"], x["chart_wire_caption"], [f'{m["gauge"]} AWG' for m in wires],
                              [wire_len(k, m) for k, m in enumerate(wires, start=1)],
                              [_num(wire_len(k, m), 2) for k, m in enumerate(wires, start=1)], None,
                              x["gauge_axis"], x["wire_axis"].format(u=lu), label_all=True)] if wires else []

    sections = [
        K.Section("capacity", "gauge", x["capacity"], x["q_capacity"].format(demand=demand_page),
                  cap_conditions, answer=cap_answer, tiles=cap_tiles, visuals=cap_visuals),
        K.Section("material", "package", x["material"], x["q_material"].format(demand=demand_page),
                  mat_conditions,
                  answer=K.Answer(x["material_label"], _num(wire_total, 2),
                                  x["material_unit_m"] if units == "metric" else x["material_unit_ft"],
                                  gauge_lines + [parts_line], live_lines=gauge_live + [parts_live]),
                  tiles=mat_tiles, visuals=mat_visuals),
        K.Section("labor", "clock", x["labor"], x["q_labor"], lab_conditions,
                  answer=K.Answer(x["labor_label"], _num(total_min, 2), x["labor_unit"], lab_lines, live_lines=lab_live),
                  visuals=lab_visuals),
    ]
    cover = [
        K.CoverLine("gauge", x["capacity"], cap_cover_value, cap_cover_unit, cap_cover, "capacity",
                    live_detail=cap_cover_live),
        K.CoverLine("package", x["material"], _num(wire_total, 2),
                    x["material_unit_m"] if units == "metric" else x["material_unit_ft"],
                    x["cover_material"].format(terminals=_g(terminal_total), ties=_g(tie_total)), "material",
                    live_detail=L(x["cover_material"], terminals=("terms_total", 0), ties=(tie_expr, 0))),
        K.CoverLine("clock", x["labor"], _num(total_min, 2), x["labor_unit"],
                    x["cover_labor"].format(hours=_num(total_h, 4)), "labor",
                    live_detail=L(x["cover_labor"], hours=("total_h", 4))),
    ]

    # ---- the cost, for PowerUser and Admin only, and only when a rate is set
    if with_costs and "unit_cost" in v:
        labor = v.get("labor_cost", r.get("total_cost", 0))
        material = v.get("material_cost", 0.0)
        unit_cost = v["unit_cost"]
        cost_conditions = [K.Condition(x["c_rate"].format(area=_area(a["area"], lang)),
                                       x["rate_value"].format(v=_num(a["rate"], 2)),
                                       live=L(x["rate_value"], v=(f"rate_a{ks[a['area']]}", 2)))
                           for a in areas if a.get("rate") is not None]
        cost_conditions.append(K.Condition(x["c_method"], method_word(r["method"], lang)))
        material_expr = "material_cost" if "material_cost" in v else "0"
        # Labor and material are shown so they add up to the cost per unit as shown (the cutting room's crew hours rule).
        (labor_shown, labor_live), (material_shown, material_live) = shown_parts(
            unit_cost, "unit_cost", [(labor, "labor_cost"), (material, material_expr)])
        sections.append(K.Section(
            "cost", "coin", x["cost"], x["q_cost"], cost_conditions,
            answer=K.Answer(x["cost_label"], _num(unit_cost, 2), "",
                            [x["cost_line"].format(labor=_num(labor_shown, 2), material=_num(material_shown, 2))],
                            live_lines=[L(x["cost_line"], labor=(labor_live, 2), material=(material_live, 2))]),
            visuals=[K.Split(x["chart_cost"], x["chart_cost_caption"],
                             [(x["labor_part"], labor, _num(labor_shown, 2), K.CHART_1),
                              (x["material_part"], material, _num(material_shown, 2), K.CHART_2)],
                             live=[labor_live, material_live])]))
        cover.append(K.CoverLine("coin", x["cost"], _num(unit_cost, 2), "",
                                 x["cover_cost"].format(labor=_num(labor_shown, 2), material=_num(material_shown, 2)),
                                 "cost", live_detail=L(x["cover_cost"], labor=(labor_live, 2),
                                                       material=(material_live, 2))))

    # Each section carries its own math, from the same tree the page shows.
    by_key = {s.key: s for s in sections}
    for step in mathview.build(r, lang, units, with_costs).steps:
        if step["key"] not in by_key:
            continue
        res = step["result"]
        shown = f"{mathview.display_number(res.value, res.decimals)} {res.unit}".strip()
        by_key[step["key"]].math.append(K.MathStep(step["title"], shown, [f.parts(lang) for f in step["formulas"]]))

    at = local_time(view["created_at"], tz)
    meta = x[f"meta_{ran_on(view)}" if ran_on(view) else "meta"].format(result=view["name"], by=view["created_by"], at=at, version=view["settings_version"],
                            units=x["units_metric"] if units == "metric" else x["units_us"])
    words = K.Words(
        report=x["report"], answers=x["answers"], section_of=x["section_of"], go_to=x["go_to"],
        conditions=x["conditions"], answer=x["answer"], math=x["math"], math_lead=x["math_lead"],
        appendix=x["appendix"], appendix_lead=x["appendix_lead"], defaults=x["defaults"],
        defaults_lead=x["defaults_lead"], no_defaults=x["no_defaults"], standalone=x["standalone"], footer=x["footer"],
    )
    appendix = [K.Table(t.title, t.columns, [[_text(c) for c in row] for row in t.rows], t.widths,
                        {i for i, c in enumerate(t.rows[0]) if isinstance(c, (Num, int, float))} if t.rows else set())
                for t in tables(view, units, lang, with_costs)]
    return K.Report(x["app"], view["name"], meta, words, cover, _defaults(view, lang), sections, appendix,
                    subject=subject(r, lang), product=r.get("product") or "")


def to_pdf(view: dict, units: str, lang: str, with_costs: bool, tz: str | None = None) -> bytes:
    return report_kit.render(pdf_report(view, lang, units, with_costs, tz))


# ----------------------------------------------------------------------------------------------- the workbook
def default_codes(r: dict) -> set[str]:
    """The math's input codes whose value came from "Defaults for a run" because the field was left blank."""
    ks = {a["area"]: k for k, a in enumerate(r.get("areas") or [], start=1)}
    out = set()
    for d in r.get("defaults_used", []):
        key = d["key"]
        if key == "demand":
            out.add("demand")
        elif key.startswith("headcount:") and key.split(":", 1)[1] in ks:
            out.add(f"people_a{ks[key.split(':', 1)[1]]}")
    return out


def _source(q: mathview.Q, lang: str) -> str:
    x = WORDS[lang]
    kind = q.src.split(":", 1)[0]
    return {"input": x["source_input"], "setting": x["source_setting"], "list": x["source_list"]}.get(kind,
                                                                                                    x["source_other"])


def _fmt(decimals: int | None) -> str:
    if decimals is None:
        return "General"
    return "#,##0" + ("." + "0" * decimals if decimals else "")


def _bare_figure(item: Any, names: set[str]) -> tuple[str, int] | None:
    """A live condition that is one figure and nothing else ("{v}"): its expression and decimals, when every cell it
    reads is in the workbook."""
    if item is None or len(item.parts) != 1 or item.parts[0][0] != "{v}":
        return None
    value = item.parts[0][1].get("v")
    if not isinstance(value, tuple) or value[1] is None:
        return None
    expr, places = value
    return (expr, places) if all(n in names for n in report_kit._names_in(expr)) else None


NUMBER = re.compile(r"-?\d{1,3}(,\d{3})*(\.\d+)?|-?\d+(\.\d+)?")


def to_xlsx(view: dict, units: str, lang: str, with_costs: bool, tz: str | None = None) -> bytes:
    from openpyxl.worksheet.hyperlink import Hyperlink
    """The report as a workbook, in the PDF's order: a summary with one line per answer and a link to its sheet, a
    sheet per section (question, conditions, answer, chart data, then its math as live formulas on named cells), the
    inputs those formulas start from, then the full tables, live on the same named cells."""
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, Reference
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.workbook.defined_name import DefinedName

    K, x = report_kit, WORDS[lang]
    r = view["result"]
    layout = pdf_report(view, lang, units, with_costs, tz)
    math = mathview.build(r, lang, units, with_costs)
    wb = Workbook()
    sans, display, mono = "Source Sans 3", "Archivo", "Consolas"
    band = PatternFill("solid", fgColor=K.BAND)
    answer_fill = PatternFill("solid", fgColor=K.ANSWER)
    warn_fill = PatternFill("solid", fgColor=K.WARN_SOFT)
    line = Side(style="thin", color=K.BORDER)
    boxed = Border(top=line, bottom=line, left=line, right=line)
    head = Font(name=sans, bold=True, color=K.INK, size=11)
    body = Font(name=sans, color=K.INK, size=11)
    strong = Font(name=sans, bold=True, color=K.INK, size=11)
    muted = Font(name=sans, color=K.MUTED, size=10)
    heading = Font(name=display, bold=True, color=K.INK, size=13)
    title_font = Font(name=display, bold=True, color=K.INK, size=18)
    code_font = Font(name=mono, color=K.SUBTLE, size=10)
    wrap = Alignment(wrap_text=True, vertical="top")
    widths = {"A": 6, "B": 46, "C": 22, "D": 16, "E": 14, "F": 70, "G": 60}

    def header_row(ws, row: int, values: list, start: int = 1):
        for k, val in enumerate(values, start=start):
            cell = ws.cell(row, k, val)
            cell.font, cell.fill, cell.border = head, band, boxed

    def typed(ws, row: int, col: int, value: Any):
        """A cell holding text (a name, a label): stored as text even when it starts with "=", so a spreadsheet never
        runs it as a formula."""
        if isinstance(value, str) and NUMBER.fullmatch(value):  # a bare number is stored as a number
            return ws.cell(row, col, float(value.replace(",", "")) if "." in value else int(value.replace(",", "")))
        cell = ws.cell(row, col, value)
        if isinstance(value, str) and value.startswith("="):
            cell.data_type = "s"
        return cell

    names: dict[str, str] = {}

    def define(code: str, ws, row: int):
        if code in wb.defined_names:
            return
        names[code] = code
        wb.defined_names[code] = DefinedName(code, attr_text=f"'{ws.title}'!$D${row}")

    summary = wb.active
    summary.title = x["summary"][:31]
    sheets = {s.key: wb.create_sheet(s.title[:31]) for s in layout.sections}
    inputs = wb.create_sheet(x["inputs_sheet"][:31])

    inputs.cell(1, 1, x["inputs_sheet"]).font = title_font
    inputs.cell(2, 1, x["inputs_lead"]).font = muted
    header_row(inputs, 4, ["", x["name"], x["code"], x["value"], x["unit"], x["from"]])
    row = 5
    defaulted = default_codes(r)
    for code, q in math.inputs.items():
        typed(inputs, row, 2, q.label).font = body
        inputs.cell(row, 3, code).font = code_font
        cell = inputs.cell(row, 4, q.value)
        cell.font = strong
        # The value as typed; shown with the page's thousands separator and the decimals it is written with.
        cell.number_format = _fmt(q.decimals if q.decimals is not None
                                  else _places(mathview.show_number(q.value)))
        inputs.cell(row, 6, x["source_default"] if code in defaulted else _source(q, lang)).font = muted
        define(code, inputs, row)
        row += 1
    for col, width in widths.items():
        inputs.column_dimensions[col].width = width

    codes = {f.code for step in math.steps for f in step["formulas"]}
    names.update({code: code for code in codes})
    known = set(names)

    def sentence(ws, row: int, col: int, words: Any, fallback: str):
        formula = K.live_formula(words, known)
        return ws.cell(row, col, formula) if formula else typed(ws, row, col, fallback)

    def live(code: str, fallback: Any) -> Any:
        return f"={code}" if code in codes else fallback

    total = len(layout.sections)
    answer_at: dict[str, int] = {}
    for n, section in enumerate(layout.sections, start=1):
        ws = sheets[section.key]
        for col, width in widths.items():
            ws.column_dimensions[col].width = width
        typed(ws, 1, 1, f'{x["section_of"].format(n=n, total=total)} · {x["app"]} · {layout.title}'
              + (f' · {layout.product}' if layout.product else '')).font = muted
        ws.cell(2, 1, section.title).font = title_font
        q = typed(ws, 3, 1, section.question)
        q.font, q.alignment = Font(name=sans, size=12, color=K.INK), wrap
        ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=6)
        ws.row_dimensions[3].height = 34
        row = 5
        ws.cell(row, 1, x["conditions"]).font = heading
        row += 1
        header_row(ws, row, [x["condition"], x["value"], "", x["marks"]], start=2)
        for cond in section.conditions:
            row += 1
            typed(ws, row, 2, cond.label).font = body
            figure = _bare_figure(cond.live, known)
            if figure:  # a figure alone ("1,500" people) stays a number, shown with the page's separator and decimals
                value = ws.cell(row, 3, f"={figure[0]}")
                value.number_format = _fmt(figure[1])
            else:
                value = sentence(ws, row, 3, cond.live, cond.value)
            value.font = strong
            tag = ws.cell(row, 5, ", ".join(cond.tags))
            tag.font = Font(name=sans, size=10, color=K.WARN if cond.warn else K.MUTED)
            if cond.warn:
                tag.fill = warn_fill
        row += 2
        ws.cell(row, 1, x["answer"]).font = heading
        row += 1
        answer_at[section.key] = row
        a = section.answer
        for cc in range(2, 7):
            for rr in range(row, row + 2 + len(a.lines)):
                ws.cell(rr, cc).fill = answer_fill
        ws.cell(row, 2, a.label).font = Font(name=sans, bold=True, size=11, color=K.MUTED)
        code = ANSWER_CODE[section.key]
        big = ws.cell(row + 1, 2, f"={code}" if code in codes else a.value)
        big.font = Font(name=display, bold=True, size=24, color=K.INK)
        big.number_format = NUMBER_FORMAT[section.key]
        big.alignment = Alignment(horizontal="left", vertical="center")
        ws.cell(row + 1, 3, a.unit).font = Font(name=display, bold=True, size=12, color=K.MUTED)
        ws.row_dimensions[row + 1].height = 30
        for k, text in enumerate(a.lines):
            words = a.live_lines[k] if k < len(a.live_lines) else None
            sentence(ws, row + 2 + k, 2, words, text).font = Font(name=sans, bold=k == 0, size=10.5, color=K.MUTED)
        row += 3 + len(a.lines)

        # The chart's data, live on the named cells, then the chart.
        chart_rows: list[tuple[str, str, Any, str]] = []  # (label, axis title, value or formula, number format)
        axis = ("", "")
        title = ""
        if section.key == "capacity":
            title, axis = x["chart_areas"], (x["area_axis"], x["units_axis"])
            for k, ar in enumerate(r["areas"], start=1):
                if ar.get("units_per_week") is not None:
                    chart_rows.append((_area(ar["area"], lang), "", live(f"units_week_a{k}", ar["units_per_week"]),
                                       "#,##0.00"))
        elif section.key == "labor":
            title, axis = x["chart_stages"], (x["stage_axis"], x["minutes_axis"])
            for s in mathview.STAGES:
                if r["minutes_by_stage"].get(s):
                    chart_rows.append((mathview.stage_name(s, lang), "",
                                       live(f"stage_min_{mathview.STAGE_CODE[s]}", r["minutes_by_stage"][s]), "#,##0.00"))
        elif section.key == "material":
            lu = "m" if units == "metric" else "ft"
            title, axis = x["chart_wire"], (x["gauge_axis"], x["wire_axis"].format(u=lu))
            for k, m in enumerate([m for m in r["material"] if m["kind"] == "wire"], start=1):
                code = f"wire_m_w{k}" if units == "metric" else f"wire_ft_w{k}"
                chart_rows.append((f'{m["gauge"]} AWG', "", live(code, _length(m["length_ft"], units)), "#,##0.00"))
        elif section.key == "cost":
            title, axis = x["chart_cost"], ("", "")
            # The same parts the answer line shows, so the chart's figures add up to the cost per unit as shown.
            split = next(vis for vis in section.visuals if isinstance(vis, K.Split))
            for (label, _value, text, _color), expr in zip(split.parts, split.live or [None] * len(split.parts),
                                                           strict=True):
                formula = expr is not None and all(name in known for name in K._names_in(expr))
                chart_rows.append((label, "", f"={expr}" if formula else float(text.replace(",", "")), "#,##0.00"))
        if chart_rows:
            header_row(ws, row, [axis[0] or x["item"], "", axis[1] or x["value"]], start=2)
            first = row + 1
            for label, _unused, val, fmt in chart_rows:
                row += 1
                typed(ws, row, 2, label).font = body
                c = ws.cell(row, 4, val)
                c.font, c.number_format = strong, fmt
            chart = BarChart()
            chart.add_data(Reference(ws, min_col=4, min_row=first - 1, max_row=row), titles_from_data=True)
            chart.set_categories(Reference(ws, min_col=2, min_row=first, max_row=row))
            chart.title, chart.x_axis.title, chart.y_axis.title = title, axis[0], axis[1]
            chart.legend = None
            for s_ in chart.series:
                s_.graphicalProperties.solidFill = K.CHART_1
                s_.graphicalProperties.line.solidFill = K.CHART_1
            chart.height, chart.width = 7.5, 16
            ws.add_chart(chart, f"I{answer_at[section.key]}")
            row += 2

        ws.cell(row, 1, x["math"]).font = heading
        row += 1
        ws.cell(row, 1, x["math_xlsx_lead"]).font = muted
        row += 1
        for i, step in enumerate(math.steps, start=1):
            if step["key"] != section.key:
                continue
            row += 1
            typed(ws, row, 1, step["title"]).font = Font(name=display, bold=True, size=11.5, color=K.INK)
            row += 1
            header_row(ws, row, ["", x["name"], x["code"], x["value"], x["unit"], x["formula"], x["numbers"]])
            row += 1
            for f in step["formulas"]:
                parts_ = f.parts(lang)
                ws.cell(row, 1, i).font = muted
                typed(ws, row, 2, f.label).font = body
                ws.cell(row, 3, f.code).font = code_font
                # Full precision in the cell, decimals only in its format: the chain carries every digit, as the
                # page does, so the workbook lands on the same figures as the tables.
                cell = ws.cell(row, 4, f"={mathview.excel(f.term, names)}")
                cell.font = strong
                # A result with no set decimals (a count) shows the decimals its numbers line writes it with.
                cell.number_format = _fmt(f.decimals if f.decimals is not None
                                          else _places(mathview.show_number(f.value)))
                ws.cell(row, 5, f.unit).font = muted
                typed(ws, row, 6, mathview.as_text(parts_["formula"])).font = body
                numbers = ws.cell(row, 7, mathview.as_text(parts_["values"]))
                numbers.data_type = "s"  # it starts with "=", and it is text to read, not a formula
                numbers.font = muted
                for col in (6, 7):
                    ws.cell(row, col).alignment = wrap
                define(f.code, ws, row)
                row += 1

    # Summary: one line per answer, each linking to its sheet, then the defaults the run used.
    ws = summary
    ws.cell(1, 1, x["app"]).font = Font(name=display, bold=True, size=20, color=K.INK)
    typed(ws, 2, 1, layout.title).font = Font(name=display, bold=True, size=14, color=K.INK)
    typed(ws, 3, 1, layout.meta).font = muted
    typed(ws, 4, 1, layout.subject).font = Font(name=sans, bold=True, size=11, color=K.INK)
    ws.cell(5, 1, x["answers"]).font = heading
    header_row(ws, 6, [x["answer"], x["value"], x["unit"], x["detail"], x["go_to_sheet"]])
    row = 6
    keys = [s.key for s in layout.sections]
    for cover in layout.cover:
        row += 1
        for cc in range(1, 6):
            ws.cell(row, cc).fill = answer_fill
        ws.cell(row, 1, cover.label).font = Font(name=sans, bold=True, size=11, color=K.MUTED)
        code = ANSWER_CODE[cover.section]
        value = ws.cell(row, 2, f"={code}" if code in codes else cover.value)
        value.font = Font(name=display, bold=True, size=16, color=K.INK)
        value.number_format = NUMBER_FORMAT[cover.section]
        ws.cell(row, 3, cover.unit).font = muted
        sentence(ws, row, 4, cover.live_detail, cover.detail).font = muted
        target = sheets[cover.section].title
        link = ws.cell(row, 5, x["section_of"].format(n=keys.index(cover.section) + 1, total=len(keys)))
        link.hyperlink = Hyperlink(ref=link.coordinate, location=f"'{target}'!A1")
        link.font = Font(name=sans, bold=True, size=11, color=K.PRIMARY, underline="single")
        ws.row_dimensions[row].height = 26
    row += 2
    ws.cell(row, 1, x["defaults"]).font = heading
    row += 1
    ws.cell(row, 1, x["defaults_lead"] if layout.defaults else x["no_defaults"]).font = muted
    if layout.defaults:
        row += 1
        header_row(ws, row, [x["name"], x["value"]])
        for d, (label, text) in zip(r.get("defaults_used", []), layout.defaults, strict=False):
            row += 1
            typed(ws, row, 1, label).font = body
            # A number that took a default (demand, people, plan year) is stored as a number, its format giving the
            # page's words around it ("1 person assigned").
            raw = d.get("value")
            cell = ws.cell(row, 2, raw if isinstance(raw, (int, float)) and not isinstance(raw, bool) else text)
            cell.font = strong
            words_ = (PAGE[lang]["people_assigned"] if d["key"].startswith("headcount:")
                      else PAGE[lang]["demand"] if d["key"] == "demand" else None)
            if not words_ and cell.data_type == "n" and d["key"] != "plan_year":  # the year reads 2027, as typed
                cell.number_format = _fmt(_shown_places(raw))
            if words_ and cell.data_type == "n":
                one, many = (w.replace('"', "").split("{n}") for w in words_)
                shown = _fmt(_places(_trimmed(float(raw), 2)))
                cell.number_format = (f'[=1]"{one[0]}"0"{one[1]}";"{many[0]}"{shown}"{many[1]}"'
                                      .replace('""', ""))
    row += 2
    ws.cell(row, 1, x["standalone_xlsx"]).font = muted
    for col, width in zip("ABCDE", (34, 18, 22, 64, 22), strict=True):
        ws.column_dimensions[col].width = width

    # Appendix: the full tables, numbers stored as numbers, live on the named cells where the math has them.
    for table in tables(view, units, lang, with_costs):
        sheet = wb.create_sheet((table.sheet or table.title)[:31])
        header_row(sheet, 1, table.columns)
        for i_row, values_ in enumerate(table.rows, start=2):
            for i_col, val in enumerate(values_, start=1):
                if isinstance(val, Num) and val.value is None:
                    cell = typed(sheet, i_row, i_col, val.text())  # a missing number, as the page shows it
                elif isinstance(val, Num):
                    formula = val.formula
                    if formula and all(name in known for name in K._names_in(formula)):
                        cell = sheet.cell(i_row, i_col, f"={formula}")
                    else:
                        cell = sheet.cell(i_row, i_col, val.value)
                    # A number the page shows with plain() drops its trailing zeros: the cell shows the decimals its
                    # text shows, with the page's thousands separator ("1,000", "2.5").
                    cell.number_format = _fmt(_places(val.text().removesuffix(val.suffix)) if val.trim
                                              else val.decimals) + (f'"{val.suffix}"' if val.suffix else "")
                else:
                    cell = typed(sheet, i_row, i_col, val)
                cell.font = body
        for col in sheet.columns:
            width = max(len(str(c.value or "")) for c in col)
            sheet.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 70)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ----------------------------------------------------------------------------------------------- the hand-off file
def handoff(view: dict) -> dict:
    """The JSON hand-off file, shape set by the conventions note v1.4, section 6: minutes, quantities and the run's
    capacity answer, never a rate or a cost."""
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
    if r.get("crew") == "experienced":
        flags.append(f"Experienced crew: the steps with a learning cushion at {r['crew_percent']:g} % of the table "
                     "minutes.")
    if view.get("one_run_changes"):
        flags.append("One-run setting changes: " + ", ".join(sorted(view["one_run_changes"])))
    for d in r.get("defaults_used", []):
        flags.append(f"Default used: {d['key']} = {d['value']}")
    out = {
        "format_version": 2, "conventions_version": "1.4", "calculator": "panel-harness-calculator",
        "app_version": view.get("app_version", APP_VERSION), "purpose": "crp", "created_at": view["created_at"],
        "settings_version": view["settings_version"],
        "order": {"name": view["name"], "quantity": r["demand"], "unit": "panels per week"},
        "work_lines": work, "material_lines": material, "capacity": _capacity(r), "flags": flags,
    }
    return strip_costs(out)


def _capacity(r: dict) -> dict:
    """The run's capacity answer as the result holds it and the page shows it (conventions note v1.4, section 6):
    copied, never worked out again. A figure the run has no people for stays null."""
    limit = next((a for a in r["areas"] if a["area"] == r["limit_area"]), None)
    return {
        "unit": "panels",
        "units_per_week": limit["units_per_week"] if limit else None,
        "limiting_area": r["limit_area"],
        "limiting_area_people": limit["headcount"] if limit else None,
        "limiting_area_people_needed": limit["headcount_needed"] if limit else None,
        "target_efficiency_percent": r["ramp_settings"]["target_percent"],
        "areas": [{"area": a["area"], "people": a["headcount"], "hours_per_person_week": a["hours_per_week"],
                   "units_per_week": a["units_per_week"],
                   "people_needed": a["headcount_needed"]} for a in r["areas"]],
        "engineering_minutes_per_job": r.get("engineering_job_minutes", 0.0),
        "units_in_job": r.get("job_units", 1),
    }


def export(kind: str, view: dict, units: str = "us", lang: str = "en", with_costs: bool = False,
           tz: str | None = None) -> tuple[bytes, str, str]:
    if kind == "json":
        return json.dumps(handoff(view), indent=2).encode(), "application/json", "json"
    if kind == "csv":
        return to_csv(view, units, lang, with_costs, tz), "text/csv; charset=utf-8", "csv"
    if kind == "xlsx":
        return (to_xlsx(view, units, lang, with_costs, tz),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx")
    return to_pdf(view, units, lang, with_costs, tz), "application/pdf", "pdf"
