"""The math behind every number (visual standard rule 16; conventions note v1.4, section 8).

Every result of a run is written as a named formula whose groups are all wrapped in parentheses (the outer and the
redundant ones too, every name and number in its own), so a reader never has to remember operator order. Each formula
is shown three ways from the same tree:

- on screen and in the PDF: plain-word names, then a line with this run's numbers in it and the result;
- in the XLSX: a live formula on code-style names;
- as plain text, for tests.

Each formula carries the exact value the calculation produced (`exact`), and the tests hold the tree, worked out at
full precision, equal to it. Decimals are for display only: the chain carries every digit, so the page, the tables,
the PDF and the workbook agree to the last digit shown.

The tree part (Q, Term, the group helpers, rendering and the spreadsheet form) is the thread calculator's, with two
functions added for the harness: round up to a tenth (people needed) and the smaller of (the limiting area).
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal
import re
from dataclasses import dataclass, field

M_PER_FT = 0.3048
STAGES = ("engineering", "assembly", "mounting", "prep_pack")
STAGE_CODE = {"engineering": "eng", "assembly": "asm", "mounting": "mnt", "prep_pack": "pp"}


# ---------------------------------------------------------------- the tree

@dataclass
class Q:
    """A named quantity: an input, a setting, a count from the wire list, a constant or an earlier result."""
    code: str
    label: str
    value: float
    decimals: int | None = None
    src: str = ""  # where it comes from: "input:<name>", "setting:<key>", "list:<what>"; "" for a constant


@dataclass
class Term:
    kind: str  # "q", "group", "fn"
    op: str = ""
    terms: list = field(default_factory=list)
    q: Q | None = None


def _leaf(x) -> Term:
    if isinstance(x, Term):
        return x
    if isinstance(x, Q):
        return Term("q", q=x)
    raise TypeError(x)


def _group(op: str, terms) -> Term:
    if len(terms) < 2:
        raise ValueError(f"A {op} group needs two terms or more")
    return Term("group", op=op, terms=[_leaf(t) for t in terms])


def add(*t): return _group("+", t)
def sub(a, b): return _group("−", (a, b))
def mul(*t): return _group("×", t)
def div(a, b): return _group("÷", (a, b))
def round_up(t): return Term("fn", op="roundUp", terms=[_leaf(t)])
def round_up_tenth(t): return Term("fn", op="roundUpTenth", terms=[_leaf(t)])
def smaller(*t): return Term("fn", op="smaller", terms=[_leaf(x) for x in t])
def to_cents(t): return Term("fn", op="toCents", terms=[_leaf(t)])


def leaf(q: Q) -> Term:
    return _leaf(q)


def rounded(value: float, decimals: int) -> float:
    """Rounded the way a spreadsheet rounds: the value is first read to 15 significant digits, then halves go away
    from zero. So 78.70485 computed as 78.70484999999999 here and 78.70485000000001 in a spreadsheet shows 78.7049 in
    both, and the page, the math, the PDF and a recalculated XLSX agree to the last digit shown."""
    if not math.isfinite(value):
        return value
    exact = Decimal(f"{value:.15g}")
    return float(exact.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP))


def show_number(value: float, decimals: int | None = None) -> str:
    """Rounded to its decimals, no thousands separator, no trailing zeros."""
    if not math.isfinite(value):
        return "—"
    v = value if decimals is None else rounded(value, decimals)
    if float(v).is_integer():
        return str(int(v))
    return f"{v:.{decimals if decimals is not None else 10}f}".rstrip("0").rstrip(".")


def display_number(value: float, decimals: int | None = None) -> str:
    """A number as the math writes it for a reader, on the screen and in the reports: as show_number, with the page's
    thousands separator ("1,500", "1,164.95"). Spreadsheet formulas keep show_number's plain digits."""
    text = show_number(value, decimals)
    sign, digits = ("-", text[1:]) if text.startswith("-") else ("", text)
    whole, dot, rest = digits.partition(".")
    if not whole.isdigit():
        return text
    return f"{sign}{int(whole):,}{dot}{rest}"


def _ceil(x: float) -> float:
    """As the engine rounds up: float noise far below a whole number is ignored (11 × 12 ÷ 3 gives 44)."""
    return float(math.ceil(round(x, 9)))


def evaluate(term: Term) -> float:
    """The term at full precision, from each quantity's own value."""
    if term.kind == "q":
        return term.q.value
    values = [evaluate(t) for t in term.terms]
    if term.kind == "fn":
        if term.op == "roundUp":
            return _ceil(values[0])
        if term.op == "roundUpTenth":
            return math.ceil(round(values[0] * 10, 9)) / 10
        if term.op == "toCents":
            return rounded(values[0], 2)
        return min(values)
    if term.op == "+":
        return sum(values)
    if term.op == "−":
        return values[0] - sum(values[1:])
    if term.op == "×":
        out = 1.0
        for v in values:
            out *= v
        return out
    out = values[0]
    for v in values[1:]:
        out /= v
    return out


FN_WORDS = {
    "en": {"roundUp": "round up of", "roundUpTenth": "round up to a tenth of", "smaller": "smaller of",
           "toCents": "rounded to two decimals of"},
    "es": {"roundUp": "redondeo hacia arriba de", "roundUpTenth": "redondeo hacia arriba a una décima de",
           "smaller": "el menor de", "toCents": "redondeo a dos decimales de"},
}


def _shown(q: Q, extra: int) -> int | None:
    """The decimals a value is written with in a numbers line: its own, plus `extra` when it is rounded at all."""
    return None if q.decimals is None else q.decimals + extra


def _as_shown(term: Term, extra: int) -> Term:
    """The same tree with every value replaced by the number the numbers line writes for it."""
    if term.kind == "q":
        d = _shown(term.q, extra)
        value = term.q.value if d is None else rounded(term.q.value, d)
        return Term("q", q=Q(term.q.code, term.q.label, value, d))
    return Term(term.kind, op=term.op, terms=[_as_shown(t, extra) for t in term.terms])


def _render(term: Term, lang: str, numbers: bool, extra: int = 0) -> list[dict]:
    if term.kind == "q":
        q = term.q
        return [{"type": "text", "text": "("},
                {"type": "number", "text": display_number(q.value, _shown(q, extra))} if numbers
                else {"type": "name", "text": q.label},
                {"type": "text", "text": ")"}]
    inner = [_render(t, lang, numbers, extra) for t in term.terms]
    joiner = {"type": "text", "text": f" {term.op} " if term.kind == "group" else ", "}
    parts: list[dict] = [{"type": "text", "text": f"{FN_WORDS[lang][term.op]} (" if term.kind == "fn" else "("}]
    for i, p in enumerate(inner):
        if i:
            parts.append(dict(joiner))
        parts.extend(p)
    parts.append({"type": "text", "text": ")"})
    return parts


def _merge(parts: list[dict]) -> list[dict]:
    out: list[dict] = []
    for p in parts:
        if out and out[-1]["type"] == "text" and p["type"] == "text":
            out[-1] = {"type": "text", "text": out[-1]["text"] + p["text"]}
        else:
            out.append(dict(p))
    return out


XL_OPS = {"+": "+", "−": "-", "×": "*", "÷": "/"}


def excel(term: Term, names: dict[str, str]) -> str:
    """The same tree as a spreadsheet formula. A quantity with a code in `names` is a reference to that named cell;
    any other quantity is a constant written as its number."""
    if term.kind == "q":
        q = term.q
        return f"({names[q.code]})" if q.code in names else f"({show_number(q.value, q.decimals)})"
    inner = [excel(t, names) for t in term.terms]
    if term.kind == "fn":
        if term.op == "roundUp":
            return f"ROUNDUP(ROUND({inner[0]},9),0)"
        if term.op == "roundUpTenth":
            return f"(ROUNDUP(ROUND({inner[0]}*10,9),0)/10)"
        if term.op == "toCents":
            return f"ROUND({inner[0]},2)"
        return f"MIN({','.join(inner)})"
    return "(" + XL_OPS[term.op].join(inner) + ")"


@dataclass
class Formula:
    code: str
    label: str
    term: Term
    decimals: int | None
    unit: str
    exact: float  # what the calculation itself produced, before any rounding
    value: float = 0.0
    computed: float = 0.0  # the formula worked out at full precision; tests hold it equal to `exact`

    def __post_init__(self):
        self.computed = evaluate(self.term)
        self.value = self.exact if self.exact is not None and math.isfinite(self.exact) else self.computed

    @property
    def result(self) -> Q:
        return Q(self.code, self.label, self.value, self.decimals)

    @property
    def extra(self) -> int:
        """How many more decimals the numbers line gives its values, so that working the line by hand from the numbers
        it writes lands on the result it writes, to the last digit (at most 6 more)."""
        target = show_number(self.value, self.decimals)
        for extra in range(0, 7):
            try:
                by_hand = evaluate(_as_shown(self.term, extra))
            except ZeroDivisionError:
                continue
            if show_number(by_hand, self.decimals) == target:
                return extra
        return 6

    def parts(self, lang: str) -> dict:
        return {
            "code": self.code,
            "formula": _merge([{"type": "name", "text": self.label}, {"type": "text", "text": " = "},
                               *_render(self.term, lang, False)]),
            "values": _merge([{"type": "text", "text": "= "}, *_render(self.term, lang, True, self.extra),
                              {"type": "text", "text": " = "},
                              {"type": "number", "text": display_number(self.value, self.decimals)}]),
            "unit": self.unit,
            "value": self.value,
            "decimals": self.decimals,
            "exact": self.exact,
        }


def as_text(parts: list[dict]) -> str:
    return "".join(p["text"] for p in parts)


# ---------------------------------------------------------------- the words

# Plain-word names (English, Spanish). Code-style names are the keys.
N = {
    # constants
    "pct": ("Percent", "Por ciento"),
    "one": ("One", "Uno"),
    "two": ("Two", "Dos"),
    "min_per_h": ("Minutes per hour", "Minutos por hora"),
    "m_per_ft": ("m per ft", "m por ft"),
    "week_n": ("Week", "Semana"),
    # counts from the wire list
    "drv": ("{driver}", "{driver}"),
    # labor
    "allowance": ("Allowance (%)", "Tolerancia (%)"),
    "mpo": ("Minutes per {per}", "Minutos por {per}"),
    "std": ("Standard minutes", "Minutos estándar"),
    "pct_line": ("Percent of its base (%)", "Porcentaje de su base (%)"),
    "crew_pace": ("Experienced crew pace (% of the table minutes)",
                  "Ritmo de la cuadrilla con experiencia (% de los minutos de la tabla)"),
    "job_units": ("Units in this job", "Unidades en este trabajo"),
    "job_min": ("Minutes for the whole job, once", "Minutos para todo el trabajo, una vez"),
    "base": ("Standard minutes before its percent lines", "Minutos estándar antes de sus líneas de porcentaje"),
    "base_allowed": ("Minutes before its percent lines, with allowance",
                     "Minutos antes de sus líneas de porcentaje, con tolerancia"),
    "stage_std": ("Standard minutes", "Minutos estándar"),
    "stage_min": ("Minutes with allowance", "Minutos con tolerancia"),
    "area_min": ("Minutes per unit", "Minutos por unidad"),
    "total_min": ("Minutes per unit, all areas", "Minutos por unidad, todas las áreas"),
    "total_h": ("Hours per unit, all areas", "Horas por unidad, todas las áreas"),
    # capacity
    "target": ("Target efficiency (%)", "Eficiencia meta (%)"),
    "h_unit": ("Hours per unit", "Horas por unidad"),
    "hpw": ("Hours per person-week", "Horas por persona a la semana"),
    "people": ("People", "Personas"),
    "demand": ("Demand (units per week)", "Demanda (unidades por semana)"),
    "units_week": ("Units per week", "Unidades por semana"),
    "units_hour": ("Units per hour", "Unidades por hora"),
    "people_needed": ("People needed", "Personas necesarias"),
    "limit_units": ("Units per week, limiting area", "Unidades por semana, área que limita"),
    "weeks": ("Ramp weeks", "Semanas de arranque"),
    "ramp_l": ("Straight-line ramp efficiency, as a fraction", "Eficiencia de rampa lineal, como fracción"),
    "ramp_eff": ("Efficiency (%)", "Eficiencia (%)"),
    "ramp_h": ("Hours per unit", "Horas por unidad"),
    "ramp_units": ("Units per week", "Unidades por semana"),
    "ramp_people": ("People needed", "Personas necesarias"),
    "std_h": ("Standard hours per unit", "Horas estándar por unidad"),
    # material
    "route": ("Route length, {g} AWG (ft)", "Largo de ruta, {g} AWG (ft)"),
    "wire_waste": ("Wire waste and service loop (%)", "Desperdicio de cable y reserva (%)"),
    "wire_ft": ("Wire per unit, {g} AWG (ft)", "Cable por unidad, {g} AWG (ft)"),
    "wire_m": ("Wire per unit, {g} AWG (m)", "Cable por unidad, {g} AWG (m)"),
    "wire_week": ("Wire per week, {g} AWG ({u})", "Cable por semana, {g} AWG ({u})"),
    "wire_total": ("Wire per unit, all gauges ({u})", "Cable por unidad, todos los calibres ({u})"),
    "ends": ("Wire ends with {code}", "Puntas de cable con {code}"),
    "spare": ("Spare terminals per type", "Terminales de repuesto por tipo"),
    "term_qty": ("Terminals per unit, {code}", "Terminales por unidad, {code}"),
    "terms_total": ("Terminals per unit, all types", "Terminales por unidad, todos los tipos"),
    "tie_waste": ("Tie waste (%)", "Desperdicio de cinchos (%)"),
    "ties_waste": ("Tie wraps with waste", "Cinchos con desperdicio"),
    "split": ("Share of tie wraps, {size} (%)", "Parte de los cinchos, {size} (%)"),
    "ties_size": ("Tie wraps per unit, {size}", "Cinchos por unidad, {size}"),
    "ties_total": ("Tie wraps per unit, all sizes", "Cinchos por unidad, todos los tamaños"),
    "cons_qty": ("{item} per unit", "{item} por unidad"),
    # cost
    "rate": ("Labor rate, {area}", "Tarifa de mano de obra, {area}"),
    "labor_cost_a": ("Labor cost per unit, {area}", "Costo de mano de obra por unidad, {area}"),
    "labor_cost": ("Labor cost per unit", "Costo de mano de obra por unidad"),
    "price": ("Price per {unit}, {item}", "Precio por {unit}, {item}"),
    "mat_cost_i": ("Material cost per unit, {item}", "Costo de material por unidad, {item}"),
    "material_cost": ("Material cost per unit", "Costo de material por unidad"),
    "unit_cost": ("Cost per unit", "Costo por unidad"),
    "labor_shown": ("Labor cost per unit, as shown", "Costo de mano de obra por unidad, como se muestra"),
    "material_shown": ("Material cost per unit, as shown", "Costo de material por unidad, como se muestra"),
    "cost_shown": ("Cost per unit, from the parts as shown", "Costo por unidad, de las partes como se muestran"),
}

DRIVERS = {
    "wires": (("Wires", "wire"), ("Cables", "cable")),
    "terminations": (("Terminations (wire ends)", "termination"), ("Terminaciones (puntas de cable)", "terminación")),
    "devices": (("Devices", "device"), ("Dispositivos", "dispositivo")),
    "bundles": (("Bundles", "bundle"), ("Mazos", "mazo")),
    "sub_bundles": (("Sub-bundles", "sub-bundle"), ("Submazos", "submazo")),
    "jumpers": (("Jumpers", "jumper"), ("Puentes", "puente")),
    "elevations": (("Elevations", "elevation"), ("Elevaciones", "elevación")),
    "grounds": (("Grounds", "ground"), ("Tierras", "tierra")),
    "cable_ft": (("Route length, all wire (ft)", "cable foot"), ("Largo de ruta, todo el cable (ft)", "pie de cable")),
    "ties": (("Tie wraps applied", "tie wrap"), ("Cinchos aplicados", "cincho")),
    "job": (("Jobs", "job"), ("Trabajos", "trabajo")),
    "unit": (("Units", "unit"), ("Unidades", "unidad")),
}

STAGE_NAMES = {"engineering": ("Engineering", "Ingeniería"), "assembly": ("Assembly", "Ensamble"),
               "mounting": ("Mounting", "Montaje"), "prep_pack": ("Prep and pack", "Preparación y empaque")}

# The shipped areas and step names, in Spanish. A name a configurator changed is shown as they wrote it.
AREAS_ES = {"Engineering": "Ingeniería", "Formboard area": "Área de formboard", "Panel area": "Área de panel"}
STEPS_ES = {
    "Job engineering": "Ingeniería del trabajo", "Wire labeling": "Etiquetado de cables",
    "Wire cutting": "Corte de cables", "Mounting devices": "Montaje de dispositivos", "Wiring": "Cableado",
    "Trim excess, fit and crimp": "Recorte, ajuste y engarce", "Point-to-point (buzz) test": "Prueba de continuidad",
    "Connect and torque": "Conexión y torque", "Final inspection": "Inspección final",
    "Unit weighed": "Pesado de la unidad", "Rack prep": "Preparación del rack", "Mount to rack": "Montaje en rack",
    "Bubble wrap": "Plástico de burbuja", "Film": "Película", "Crate": "Huacal", "Skid anchoring": "Anclaje a la tarima",
    "Strapping": "Flejado", "Import/export declaration": "Declaración de importación y exportación",
    "Terminal strip IDs": "Identificación de tiras de terminales",
    "Bundle and sub-bundle IDs": "Identificación de mazos y submazos",
    "Count point-to-point wires": "Conteo de cables punto a punto", "Jumpers (engineering)": "Puentes (ingeniería)",
    "Elevations (engineering)": "Elevaciones (ingeniería)", "Grounds (engineering)": "Tierras (ingeniería)",
    "Cable consumption": "Consumo de cable", "Terminations (engineering)": "Terminaciones (ingeniería)",
    "Tie wraps (engineering)": "Cinchos (ingeniería)", "Formboard tooling": "Herramental del formboard",
    "1:1 plot and board setup": "Plano 1:1 y preparación del tablero", "Kitting and cut to length": "Kit y corte a medida",
    "Wire marking": "Marcado de cables", "Main bundle forming": "Formado del mazo principal",
    "Sub-bundle forming": "Formado de submazos", "Tie wrapping": "Encinchado",
    "Hold bundles to board": "Sujetar los mazos al tablero", "Add jumpers": "Agregar puentes", "Lacing": "Amarre",
    "Trim excess": "Recorte de excedentes", "Fit and crimp": "Ajuste y engarce", "Buzz test": "Prueba de continuidad",
    "Visual inspection": "Inspección visual", "Fit against elevations": "Ajuste a las elevaciones",
    "Tie to clamps": "Sujetar a las abrazaderas", "Tie to anchors": "Sujetar a las anclas",
    "Visual inspection, mounting": "Inspección visual, montaje",
}
SIZES = {"medium": ("medium", "mediano"), "small": ("small", "chico"), "long": ("long", "largo")}

# The shipped catalog's generic example names (the seed file's wire master, terminal lookup, tie-wrap parts and
# consumables) and their units, in Spanish (the page's lib/settingValueWords.ts MATERIALS_ES, which a test holds equal).
# A name or unit that is not word for word a shipped one stays as typed; part codes and gauges are not translated.
MATERIALS_ES = {
    "Wire, 10 AWG": "Cable, 10 AWG",
    "Wire, 12 AWG": "Cable, 12 AWG",
    "Wire, 14 AWG": "Cable, 14 AWG",
    "Wire, 16 AWG": "Cable, 16 AWG",
    "Wire, 18 AWG": "Cable, 18 AWG",
    "Wire, 20 AWG": "Cable, 20 AWG",
    "Ring terminal, 16-14 AWG, #8 stud": "Terminal de anillo, 16-14 AWG, perno #8",
    "Ring terminal, 12-10 AWG, #10 stud": "Terminal de anillo, 12-10 AWG, perno #10",
    "Ferrule, 18 AWG": "Puntera, 18 AWG",
    "Ferrule, 14 AWG": "Puntera, 14 AWG",
    "Fork terminal, 16-14 AWG, #6 stud": "Terminal de horquilla, 16-14 AWG, perno #6",
    "Tie wrap, medium": "Cincho, mediano",
    "Tie wrap, small": "Cincho, chico",
    "Tie wrap, long": "Cincho, largo",
    "Tape": "Cinta",
    "ID tag": "Etiqueta de identificación",
    "Carton": "Caja de cartón",
    "Pallet": "Tarima",
}
MATERIAL_UNITS_ES = {"pc": "pz", "roll": "rollo"}


def material_name(name: str, lang: str) -> str:
    """A material line's name: a shipped catalog name in the language, any other as written."""
    return MATERIALS_ES.get(name, name) if lang == "es" else name


def material_unit(unit: str, lang: str) -> str:
    """A material line's unit: a shipped unit in the language, any other as written."""
    return MATERIAL_UNITS_ES.get(unit, unit) if lang == "es" else unit

STEP_TITLES = {
    "stage": ("Labor, {stage}", "Mano de obra, {stage}"),
    "minutes": ("Minutes per unit, by area", "Minutos por unidad, por área"),
    "capacity": ("Capacity, {area}", "Capacidad, {area}"),
    "limit": ("The limiting area", "El área que limita"),
    "ramp": ("Ramp-up, {area}", "Arranque, {area}"),
    "wire": ("Wire", "Cable"),
    "terminals": ("Terminals", "Terminales"),
    "ties": ("Tie wraps", "Cinchos"),
    "labor_cost": ("Labor cost", "Costo de mano de obra"),
    "material_cost": ("Material cost", "Costo de material"),
    "cost": ("Cost per unit", "Costo por unidad"),
    "shown": ("Labor and material as the answer shows them", "Mano de obra y material como los muestra la respuesta"),
}

UNITS = {"min": ("min", "min"), "h": ("h", "h"), "units": ("units", "unidades"), "units_h": ("units/h", "unidades/h"),
         "people": ("people", "personas"), "ft": ("ft", "ft"), "m": ("m", "m"), "pc": ("pc", "pz"),
         "%": ("%", "%"), "": ("", "")}


def area_name(area: str, lang: str) -> str:
    return AREAS_ES.get(area, area) if lang == "es" else area


def step_name(step: str, lang: str) -> str:
    return STEPS_ES.get(step, step) if lang == "es" else step


def stage_name(stage: str, lang: str) -> str:
    pair = STAGE_NAMES.get(stage)
    return pair[0 if lang == "en" else 1] if pair else stage


def safe(text: str) -> str:
    """A part of a spreadsheet name: letters, digits and underscores only."""
    return re.sub(r"[^A-Za-z0-9]+", "_", str(text)).strip("_") or "x"


class Builder:
    """Collects the steps of one run. Each quantity gets a code-style name; `cs` keeps one line's, area's or item's
    names apart from the next."""

    def __init__(self, lang: str):
        self.lang = lang
        self.i = 0 if lang == "en" else 1
        self.steps: list[dict] = []
        self.inputs: dict[str, Q] = {}

    def name(self, key: str, suffix: str = "", **fill) -> str:
        base = N[key][self.i].format(**fill) if fill else N[key][self.i]
        if not suffix:
            return base
        # "Standard minutes (min)" + "Wiring" -> "Standard minutes, Wiring (min)"
        if base.endswith(")") and " (" in base:
            head, tail = base.rsplit(" (", 1)
            return f"{head}, {suffix} ({tail}"
        return f"{base}, {suffix}"

    def q(self, key: str, value: float, decimals: int | None = None, suffix: str = "", cs: str = "",
          constant: bool = False, src: str = "", label: str | None = None, **fill) -> Q:
        quantity = Q(key + cs, label or self.name(key, suffix, **fill), float(value), decimals, src)
        if not constant:
            self.inputs.setdefault(quantity.code, quantity)
        return self.inputs.get(quantity.code, quantity) if not constant else quantity

    def f(self, key: str, term: Term, decimals: int | None, unit: str, exact: float, suffix: str = "",
          cs: str = "", **fill) -> Formula:
        return Formula(key + cs, self.name(key, suffix, **fill), term, decimals, UNITS[unit][self.i], exact)

    def step(self, key: str, title: str, formulas: list[Formula], result: Formula, ref: str = ""):
        self.steps.append({"key": key, "title": title, "formulas": formulas, "result": result, "ref": ref})


def _sum(terms: list) -> Term:
    return add(*terms) if len(terms) > 1 else _leaf(terms[0])


def build(result: dict, lang: str, units: str, shows_costs: bool) -> Builder:
    """Every result of one run as named formulas, in the order the calculation works them out: each stage's labor
    lines, the minutes per area, each area's capacity, the limiting area and its ramp-up, the material, then the cost
    (PowerUser and Admin only)."""
    b = Builder(lang)
    i = b.i
    metric = units == "metric"
    if not result.get("lines"):
        return b

    def C(key: str, v: float, **fill) -> Q:  # a constant, written as its number
        return b.q(key, v, constant=True, **fill)

    PCT, ONE, TWO, SIXTY = C("pct", 100), C("one", 1), C("two", 2), C("min_per_h", 60)
    legacy = result.get("mode") == "legacy"
    allowance = b.q("allowance", result["allowance_percent"], src="setting:allowance_percent")
    with_allowance = add(ONE, div(allowance, PCT))
    drivers = result.get("drivers", {})
    job_units = b.q("job_units", result.get("job_units", 1), src="input:job_units")
    crew_pace = (b.q("crew_pace", result["crew_percent"], src="setting:experienced_crew_percent")
                 if result.get("crew") == "experienced" and result.get("crew_percent") is not None else None)

    def driver(key: str) -> Q:
        label, _per = DRIVERS.get(key, ((key, key), (key, key)))[i]
        value = drivers.get(key, {}).get("value", 0)
        return b.q("drv", value, cs="_" + safe(key), src=f"list:{key}", label=label)

    # ------------------------------------------------------------ labor, stage by stage
    lines = result["lines"]
    stage_std: dict[str, Formula] = {}
    stage_min: dict[str, Formula] = {}
    for stage in STAGES:
        mine = [(n, line) for n, line in enumerate(lines, start=1) if line["stage"] == stage]
        if not mine:
            continue
        sc = STAGE_CODE[stage]
        fs: list[Formula] = []
        std_of: dict[int, Formula] = {}
        for n, line in mine:
            if line["kind"] == "percent":
                continue
            per = DRIVERS.get(line["driver"], ((line["driver"], line["driver"]),) * 2)[i][1]
            mpo = b.q("mpo", line["minutes_per_occurrence"], suffix=step_name(line["step"], lang), cs=f"_l{n}",
                      src="setting:methods", per=per)
            term = mul(driver(line["driver"]), mpo)
            if "crew_percent" in line and crew_pace is not None:
                term = mul(driver(line["driver"]), mpo, div(crew_pace, PCT))
            if line.get("one_time"):
                term = div(term, job_units)
            std = b.f("std", term, 4, "min", line["standard_minutes"], step_name(line["step"], lang), f"_l{n}")
            fs.append(std)
            std_of[n] = std
        percent = [(n, line) for n, line in mine if line["kind"] == "percent"]
        base: Formula | None = None
        base_allowed: Formula | None = None
        if any(stage in line["base"] for _, line in percent) and std_of:
            base = b.f("base", _sum([f.result for f in std_of.values()]), 4, "min",
                       sum(f.exact for f in std_of.values()), stage_name(stage, lang), f"_{sc}")
            fs.append(base)
            if legacy:
                base_allowed = b.f("base_allowed", mul(base.result, with_allowance), 4, "min",
                                   base.exact * (1 + result["allowance_percent"] / 100), stage_name(stage, lang),
                                   f"_{sc}")
                fs.append(base_allowed)
        for n, line in percent:
            terms = []
            for bs in line["base"]:
                if bs == stage:
                    if base is not None:
                        terms.append((base_allowed or base).result)
                elif bs in stage_std:
                    terms.append((stage_min[bs] if legacy else stage_std[bs]).result)
            if not terms:
                continue
            share = b.q("pct_line", line["percent"], suffix=step_name(line["step"], lang), cs=f"_l{n}",
                        src="setting:methods")
            std = b.f("std", mul(_sum(terms), div(share, PCT)), 4, "min", line["standard_minutes"],
                      step_name(line["step"], lang), f"_l{n}")
            fs.append(std)
            std_of[n] = std
        total = b.f("stage_std", _sum([std_of[n].result for n, _ in mine if n in std_of]), 4, "min",
                    sum(line["standard_minutes"] for _, line in mine), stage_name(stage, lang), f"_{sc}")
        allowed = b.f("stage_min", mul(total.result, with_allowance), 4, "min",
                      result.get("minutes_by_stage", {}).get(stage, sum(line["minutes"] for _, line in mine)),
                      stage_name(stage, lang), f"_{sc}")
        fs += [total, allowed]
        if stage == "engineering":
            fs.append(b.f("job_min", mul(allowed.result, job_units), 4, "min",
                          result.get("engineering_job_minutes", allowed.exact), stage_name(stage, lang), f"_{sc}"))
        stage_std[stage], stage_min[stage] = total, allowed
        b.step("labor", STEP_TITLES["stage"][i].format(stage=stage_name(stage, lang)), fs, allowed, ref=f"stage:{stage}")

    # ------------------------------------------------------------ minutes per area
    stage_area = dict(result.get("area_map") or {})
    for line in lines:
        stage_area.setdefault(line["stage"], line["area"])
    areas = result["areas"]
    area_min: dict[str, Formula] = {}
    fs = []
    for k, a in enumerate(areas, start=1):
        parts = [stage_min[s].result for s in STAGES if s in stage_min and stage_area.get(s) == a["area"]]
        if not parts:
            continue
        f = b.f("area_min", _sum(parts), 4, "min", a["minutes"], area_name(a["area"], lang), f"_a{k}")
        fs.append(f)
        area_min[a["area"]] = f
    total_min = b.f("total_min", _sum([f.result for f in area_min.values()]), 4, "min", result["total_minutes"])
    total_h = b.f("total_h", div(total_min.result, SIXTY), 4, "h", result["total_hours"])
    fs += [total_min, total_h]
    b.step("labor", STEP_TITLES["minutes"][i], fs, total_min, ref="minutes")

    # ------------------------------------------------------------ capacity, area by area
    ramp_settings = result.get("ramp_settings") or {}
    shop = [a for a in areas if a["efficiency"] != 1.0]
    target_value = ramp_settings.get("target_percent", (shop[0]["efficiency"] * 100) if shop else 100)
    target = b.q("target", target_value, src="setting:target_efficiency_percent")
    demand = b.q("demand", result["demand"], src="input:demand")
    hour_of: dict[str, Formula] = {}
    units_of: dict[str, Formula] = {}
    people_of: dict[str, Q] = {}
    hpw_of: dict[str, Q] = {}
    for k, a in enumerate(areas, start=1):
        name = area_name(a["area"], lang)
        if a["area"] not in area_min:
            continue
        fs = []
        per_hour = div(area_min[a["area"]].result, SIXTY)
        term = per_hour if a["efficiency"] == 1.0 else div(per_hour, div(target, PCT))
        h_unit = b.f("h_unit", term, 4, "h", a["hours_per_unit"], name, f"_a{k}")
        fs.append(h_unit)
        hour_of[a["area"]] = h_unit
        hpw = b.q("hpw", a["hours_per_week"], suffix=name, cs=f"_a{k}", src="setting:hours_per_week")
        hpw_of[a["area"]] = hpw
        last = None
        if a.get("headcount") is not None and a["hours_per_unit"]:
            people = b.q("people", a["headcount"], suffix=name, cs=f"_a{k}", src="input:headcount")
            people_of[a["area"]] = people
            units = b.f("units_week", div(mul(people, hpw), h_unit.result), 2, "units", a["units_per_week"], name,
                        f"_a{k}")
            per_h = b.f("units_hour", div(people, h_unit.result), 4, "units_h", a["units_per_hour"], name, f"_a{k}")
            fs += [units, per_h]
            units_of[a["area"]] = units
            last = units
        needed = b.f("people_needed", round_up_tenth(div(mul(demand, h_unit.result), hpw)), 1, "people",
                     a["headcount_needed"], name, f"_a{k}")
        fs.append(needed)
        b.step("capacity", STEP_TITLES["capacity"][i].format(area=name), fs, last or needed, ref=f"area:{a['area']}")

    if units_of:
        values = [f.result for f in units_of.values()]
        limit = b.f("limit_units", smaller(*values) if len(values) > 1 else _leaf(values[0]), 2, "units",
                    min(f.exact for f in units_of.values()))
        b.step("capacity", STEP_TITLES["limit"][i], [limit], limit, ref="limit")

    # The ramp-up, for the limiting area (or the first shop area when no headcount names a limit).
    ramp_area = result.get("limit_area") or (shop[0]["area"] if shop else None)
    ramp = result.get("ramp") or []
    ramps = ramp_area and next((x for x in areas if x["area"] == ramp_area), {}).get("efficiency") != 1.0
    if ramps and ramp and ramp_settings and ramp_area in area_min:  # Engineering never ramps: nothing to work out
        a = next(x for x in areas if x["area"] == ramp_area)
        k = areas.index(a) + 1
        name = area_name(ramp_area, lang)
        weeks = b.q("weeks", ramp_settings["weeks"], src="setting:ramp_weeks")
        curve = ramp_settings["curve"]
        std_h = b.f("std_h", div(area_min[ramp_area].result, SIXTY), 4, "h", a["standard_hours"], name, f"_a{k}")
        fs = [std_h]
        last_f = std_h
        for row in ramp:
            n = row["week"]
            sfx = {"en": f"week {n}", "es": f"semana {n}"}[lang]
            cs = f"_n{n}"
            eff_exact = row["efficiency"] * 100
            if curve == "none":
                eff = b.f("ramp_eff", leaf(target), 4, "%", eff_exact, sfx, cs)
            else:
                share = b.f("ramp_l", mul(div(target, PCT), div(C("week_n", n), weeks)), 6, "",
                            (ramp_settings["target_percent"] / 100) * n / ramp_settings["weeks"], sfx, cs)
                fs.append(share)
                s = share.result
                if curve == "linear":
                    term = mul(s, PCT)
                elif curve == "slow":
                    term = mul(s, s, PCT)
                elif legacy:
                    term = mul(mul(s, sub(TWO, s)), PCT)
                else:
                    term = smaller(mul(mul(s, sub(TWO, s)), PCT), target)
                eff = b.f("ramp_eff", term, 4, "%", eff_exact, sfx, cs)
            fs.append(eff)
            cell = row["areas"].get(ramp_area, {})
            hours = b.f("ramp_h", div(std_h.result, div(eff.result, PCT)), 4, "h", cell.get("hours_per_unit"), sfx, cs)
            fs.append(hours)
            last_f = hours
            if ramp_area in people_of and cell.get("units_per_week") is not None:
                units = b.f("ramp_units", div(mul(people_of[ramp_area], hpw_of[ramp_area]), hours.result), 2, "units",
                            cell["units_per_week"], sfx, cs)
                fs.append(units)
                last_f = units
            needed = b.f("ramp_people", round_up_tenth(div(mul(demand, hours.result), hpw_of[ramp_area])), 1, "people",
                         cell.get("headcount_needed"), sfx, cs)
            fs.append(needed)
        b.step("capacity", STEP_TITLES["ramp"][i].format(area=name), fs, last_f, ref="ramp")

    # ------------------------------------------------------------ material
    material = result.get("material") or []
    length_unit = "m" if metric else "ft"
    wires = [m for m in material if m["kind"] == "wire"]
    wire_q: dict[int, Formula] = {}  # the wire quantity in the unit the wire master issues it in, for the cost
    if wires:
        fs = []
        shown = []
        waste = b.q("wire_waste", wires[0]["waste_percent"], src="setting:wire_waste_percent")
        for k, m in enumerate(wires, start=1):
            g = m["gauge"]
            cs = f"_w{k}"
            route = b.q("route", m["route_ft"], cs=cs, src="list:route", g=g)
            ft = b.f("wire_ft", mul(route, add(ONE, div(waste, PCT))), 2, "ft", m["length_ft"], cs=cs, g=g)
            fs.append(ft)
            in_m = None
            if metric or m["unit"] == "m":
                in_m = b.f("wire_m", mul(ft.result, C("m_per_ft", M_PER_FT)), 2, "m", m["length_ft"] * M_PER_FT,
                           cs=cs, g=g)
                fs.append(in_m)
            per_unit = in_m if metric else ft
            shown.append(per_unit)
            wire_q[k] = in_m if m["unit"] == "m" else ft
            week_exact = per_unit.exact * result["demand"]
            fs.append(b.f("wire_week", mul(per_unit.result, demand), 2, length_unit, week_exact, cs=cs, g=g,
                          u=length_unit))
        total = b.f("wire_total", _sum([f.result for f in shown]), 2, length_unit, sum(f.exact for f in shown),
                    u=length_unit)
        fs.append(total)
        b.step("material", STEP_TITLES["wire"][i], fs, total, ref="wire")

    terms_ = [m for m in material if m["kind"] == "terminal"]
    term_q: dict[int, Formula] = {}
    if terms_:
        fs = []
        spare = b.q("spare", terms_[0]["spare"], src="setting:spare_terminals")
        for k, m in enumerate(terms_, start=1):
            ends = b.q("ends", m["ends"], cs=f"_t{k}", src="list:terminals", code=m["code"])
            f = b.f("term_qty", add(ends, spare), None, "pc", m["quantity"], cs=f"_t{k}", code=m["code"])
            fs.append(f)
            term_q[k] = f
        total = b.f("terms_total", _sum([f.result for f in term_q.values()]), None, "pc",
                    sum(f.exact for f in term_q.values()))
        fs.append(total)
        b.step("material", STEP_TITLES["terminals"][i], fs, total, ref="terminals")

    ties = [m for m in material if m["kind"] == "tie" and "ties" in m]
    tie_q: dict[int, Formula] = {}
    if ties:
        tie_waste = b.q("tie_waste", ties[0]["waste_percent"], src="setting:tie_waste_percent")
        with_waste = b.f("ties_waste", mul(driver("ties"), add(ONE, div(tie_waste, PCT))), 2, "pc",
                         ties[0]["ties"] * (1 + ties[0]["waste_percent"] / 100))
        fs = [with_waste]
        for k, m in enumerate(ties, start=1):
            size = SIZES.get(m["size"], (m["size"], m["size"]))[i]
            split = b.q("split", m["split_percent"], cs=f"_z{k}", src="setting:tie_split_percent", size=size)
            f = b.f("ties_size", round_up(mul(with_waste.result, div(split, PCT))), 0, "pc", m["quantity"],
                    cs=f"_z{k}", size=size)
            fs.append(f)
            tie_q[k] = f
        ties_total = b.f("ties_total", _sum([f.result for f in tie_q.values()]), None, "pc",
                         sum(f.exact for f in tie_q.values()))
        fs.append(ties_total)
        b.step("material", STEP_TITLES["ties"][i], fs, ties_total, ref="ties")

    # ------------------------------------------------------------ cost, for PowerUser and Admin
    if shows_costs and any(a.get("rate") is not None for a in areas):
        fs = []
        labor_parts = []
        for k, a in enumerate(areas, start=1):
            if a.get("rate") is None or a["area"] not in area_min:
                continue
            name = area_name(a["area"], lang)
            rate = b.q("rate", a["rate"], cs=f"_a{k}", src="setting:rates", area=name)
            f = b.f("labor_cost_a", mul(div(area_min[a["area"]].result, SIXTY), rate), 2, "", a["cost"], cs=f"_a{k}",
                    area=name)
            fs.append(f)
            labor_parts.append(f)
        labor = b.f("labor_cost", _sum([f.result for f in labor_parts]), 2, "", sum(f.exact for f in labor_parts))
        fs.append(labor)
        b.step("cost", STEP_TITLES["labor_cost"][i], fs, labor, ref="labor_cost")

        fs = []
        mat_parts = []
        counters = {"wire": 0, "terminal": 0, "tie": 0, "consumable": 0}
        for n, m in enumerate(material, start=1):
            counters[m["kind"]] = counters.get(m["kind"], 0) + 1
            k = counters[m["kind"]]
            if m.get("cost_per_unit") is None or m.get("cost") is None:
                continue
            item = material_name(m["item"], lang)
            if m["kind"] == "wire" and k in wire_q:
                qty = wire_q[k].result
            elif m["kind"] == "terminal" and k in term_q:
                qty = term_q[k].result
            elif m["kind"] == "tie" and k in tie_q:
                qty = tie_q[k].result
            else:
                qty = b.q("cons_qty", m["quantity"], cs=f"_c{n}", src="setting:consumables", item=item)
            price = b.q("price", m["cost_per_unit"], cs=f"_p{n}", src="setting:prices", item=item,
                        unit=material_unit(m["unit"], lang))
            f = b.f("mat_cost_i", mul(qty, price), 4, "", m["cost"], cs=f"_m{n}", item=item)
            fs.append(f)
            mat_parts.append(f)
        if mat_parts:
            mat = b.f("material_cost", _sum([f.result for f in mat_parts]), 2, "", sum(f.exact for f in mat_parts))
            fs.append(mat)
            b.step("cost", STEP_TITLES["material_cost"][i], fs, mat, ref="material_cost")
            unit_cost = b.f("unit_cost", add(labor.result, mat.result), 2, "", labor.exact + mat.exact)
        else:
            unit_cost = b.f("unit_cost", leaf(labor.result), 2, "", labor.exact)
        b.step("cost", STEP_TITLES["cost"][i], [unit_cost], unit_cost, ref="cost")
        if mat_parts:
            # Each part rounded to two decimals; when the two then miss the cost per unit as shown by a hundredth, the
            # part whose rounding moved it furthest takes it: it is the cost as shown less the other part as shown.
            total = rounded(unit_cost.value, 2)
            cut = [rounded(p.value, 2) for p in (labor, mat)]
            takes = taking_part(unit_cost.value, labor.value, mat.value)
            shown: list[Formula] = []
            for k, (key, part) in enumerate((("labor_shown", labor), ("material_shown", mat))):
                if k == takes:
                    continue
                shown.append(b.f(key, to_cents(part.result), 2, "", cut[k]))
            if takes is not None:
                key, other = ("labor_shown", shown[0]) if takes == 0 else ("material_shown", shown[0])
                shown.insert(takes, b.f(key, sub(to_cents(unit_cost.result), other.result), 2, "",
                                        rounded(total - other.value, 2)))
            back = b.f("cost_shown", add(shown[0].result, shown[1].result), 2, "", total)
            b.step("cost", STEP_TITLES["shown"][i], [*shown, back], back, ref="cost_shown")
    return b


def taking_part(total: float, a: float, b: float) -> int | None:
    """Which of two parts takes the hundredth their rounded values miss of the rounded total (0 or 1), or None when
    they add up already: the one whose rounding moved it furthest the other way, the reports' rule
    (exports.shown_parts)."""
    gap = round(rounded(total, 2) - rounded(a, 2) - rounded(b, 2), 2)
    if gap == 0:
        return None
    moved_a, moved_b = a - rounded(a, 2), b - rounded(b, 2)
    if gap > 0:
        return 0 if moved_a >= moved_b else 1
    return 0 if moved_a <= moved_b else 1


def steps(result: dict, lang: str, units: str, shows_costs: bool) -> list[dict]:
    """The steps as the page and the PDF show them."""
    b = build(result, lang, units, shows_costs)
    return [{
        "key": s["key"], "title": s["title"], "ref": s["ref"],
        "result": f'{display_number(s["result"].value, s["result"].decimals)} {s["result"].unit}'.strip(),
        "formulas": [f.parts(lang) for f in s["formulas"]],
    } for s in b.steps]


def values(result: dict, lang: str, units: str, shows_costs: bool) -> dict[str, float]:
    """Every formula's value by code, so a sentence or a tile shows exactly the number its math lands on."""
    return {f.code: f.value for s in build(result, lang, units, shows_costs).steps for f in s["formulas"]}
