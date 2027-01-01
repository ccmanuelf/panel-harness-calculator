"""Spanish for the texts the app itself writes: the settings' names, units and notes, the warnings, counts notes,
legacy rules and engine part names a result carries, the refusals raised through HTTPException, MissingSetting or
WireListError, and the framework's field checks by their type. The framework's other words, such as "Not Found",
stay English.

The English stays where it is written (the seed file, the engine, the routes); `say` turns those texts into Spanish.
The page shows the settings from its own locale files, which a test holds equal to the Spanish here, so the page and
the reports never disagree on a setting's words. Step, area and product type names reuse the Spanish the
math view and the reports already use (mathview.STEPS_ES, AREAS_ES; exports.PRODUCTS_ES).

A text `say` does not know comes back unchanged: a name a configurator or the wire list wrote stays as written.
"""

from __future__ import annotations

import re
from functools import cache

from . import mathview
from .settings_store import seed_settings

# Every setting, by its key: Spanish name, unit and note. The English is the seed file's.
SETTINGS = {
    "allowance_percent": ("Tolerancia (personal, fatiga y demora)", "% de los minutos estándar",
                          "Valor de fábrica para la tolerancia por necesidades personales, fatiga y demoras; "
                          "reemplácelo con el suyo."),
    "rates": ("Tarifa de mano de obra por área", "$/h",
              "Solo un valor de ejemplo. Las tarifas se fijan por prospecto o por proyecto; no viene ninguna tarifa "
              "real."),
    "product_types": ("Tipos de producto", "lista", ""),
    "method_by_product": ("Método por tipo de producto", "elección",
                          "Sin un valor por defecto único: un Usuario avanzado o un Administrador elige punto a punto "
                          "o formboard para cada tipo de producto. Una corrida se detiene hasta que se fije."),
    "area_map": ("Área por línea", "elección", "Asignación propuesta; se puede editar."),
    "labeling_methods": ("Minutos por método de etiquetado", "min por cable", ""),
    "cutting_methods": ("Minutos por método de corte", "min por cable",
                        "Valores de fábrica; reemplácelos con sus propios minutos medidos."),
    "engineering_per_cable_foot": ("Ingeniería por pie de cable", "min por ft",
                                   "Fijado para personas que todavía aprenden los diagramas, los símbolos y las "
                                   "rutas."),
    "experienced_crew_percent": ("Ritmo de la cuadrilla con experiencia", "% de los minutos de la tabla",
                                 "Una cuadrilla con experiencia hace los pasos con margen de aprendizaje en esta parte "
                                 "de los minutos de la tabla. Los minutos de la tabla están fijados para personas que "
                                 "aún no dominan el trabajo y son unas 3 veces los de un estudio publicado, así que un "
                                 "tercio es el estimado inicial. Reemplácelo con el ritmo que usted mida."),
    "experienced_crew_steps": ("Pasos con margen de aprendizaje", "ids de paso por método",
                               "Los pasos que una cuadrilla con experiencia hace más rápido: los de manejo por cable "
                               "y, en punto a punto, el paso de cableado, que una guía de estimación publicada "
                               "comprueba. La ingeniería y el montaje quedan fuera hasta que una cifra publicada o "
                               "medida los compruebe. Para incluir un paso, agregue su id."),
    "hours_per_week": ("Horas por persona a la semana", "h",
                       "En blanco = el máximo legal en México para el año del plan."),
    "legal_max_hours": ("Máximo legal de horas por semana, México", "h",
                        "Reforma laboral de 2026: 48 h en 2026, bajando a 40 h en 2030. Los años antes de 2026 usan "
                        "48; los años después de 2030 usan 40."),
    "target_efficiency_percent": ("Eficiencia meta", "%", "Valor de fábrica; reemplácelo con el suyo."),
    "ramp_weeks": ("Semanas de arranque", "semanas", ""),
    "ramp_curve": ("Curva de arranque", "elección",
                   "linear (lineal), slow (inicio lento), quick (inicio rápido) o none (sin arranque)."),
    "wire_waste_percent": ("Desperdicio de cable y reserva", "% del largo de ruta",
                           "Por tipo de producto: la holgura en cada punta más la pérdida al cortar."),
    "mounting_layout_elevations": ("Elevaciones de la distribución de montaje", "cantidad por tipo de producto",
                                   "No viene ninguna."),
    "tie_spacing_in": ("Espaciado de cinchos", "in", "Propuesto; reemplácelo con su propio estándar."),
    "tie_waste_percent": ("Desperdicio de cinchos", "% de los cinchos aplicados", "Propuesto; solo material."),
    "tie_split_percent": ("Reparto de cinchos por tamaño", "% mediano / chico / largo",
                          "Propuesto; reemplácelo con su propio reparto."),
    "spare_terminals": ("Terminales de repuesto", "por tipo de terminal",
                        "Terminales de repuesto que se suman por cada tipo de terminal usado."),
    "import_export_declaration": ("Declaración de importación y exportación", "encendido/apagado", ""),
    "run_defaults": ("Valores por defecto para una corrida",
                     "se usan cuando la pantalla Calcular deja un campo en blanco",
                     "Un campo en blanco en la pantalla Calcular toma estos: una unidad a la semana, una persona por "
                     "área, el primer tipo de producto, los primeros métodos de etiquetado y de corte, una cuadrilla en "
                     "aprendizaje y una unidad en el trabajo. El resultado lista cada valor que salió de aquí."),
    "legacy": ("Interruptor de reglas anteriores", "encendido/apagado",
               "Encendido reproduce las reglas de las hojas anteriores, solo para la comprobación contra esas hojas."),
    "methods": ("Tablas de métodos", "min por ocurrencia", ""),
    "terminal_lookup": ("Tabla de terminales", "tabla", "Ejemplos genéricos; reemplácelos con sus propias partes."),
    "wire_master": ("Catálogo de cables", "tabla", "Ejemplos genéricos; reemplácelos con sus propias partes."),
    "tie_wraps": ("Partes de cinchos", "tabla", ""),
    "consumables": ("Consumibles por unidad", "tabla",
                    "Ejemplos genéricos; las cantidades por tablero son valores de ejemplo."),
}

# The note the seed file's first settings version carries (shown to configurators in the version list).
SHIPPED_VERSION_NOTE = ("Shipped defaults", "Valores de fábrica")

# Words the app writes into a result's own fields, in English and Spanish (the page's run.nameHint and sample words,
# which a test holds equal). A blank run name is stored as "" since Dec 23; "Untitled run" is what earlier versions
# stored. The sample fills its name, product and description in the page's language, so a saved sample holds either.
UNTITLED = ("Untitled run", "Corrida sin nombre")
SAMPLE_WORDS = {
    "name": ("Sample control cabinet", "Gabinete de control de muestra"),
    "product": ("Control cabinet, model CC-500", "Gabinete de control, modelo CC-500"),
    "description": ("Made-up product for the published sample cabinet",
                    "Producto inventado para el gabinete de muestra publicado"),
}

# The field names inside the settings' tables and the run defaults (the page's lib/settingValueWords.ts FIELDS_ES,
# which a test holds equal), for the paths of a changed entry in the reports.
FIELDS = {
    "product_type": "Tipo de producto", "demand": "Demanda", "headcount": "Personas por área",
    "labeling": "Método de etiquetado", "cutting": "Método de corte", "crew": "Cuadrilla",
    "job_units": "Unidades en este trabajo", "id": "Clave", "name": "Nombre", "stage": "Etapa",
    "driver": "Se cuenta por", "minutes": "Minutos", "kind": "Tipo", "percent": "Porcentaje", "base": "Base",
    "part": "Parte", "code": "Código", "gauge": "Calibre", "unit": "Unidad", "cost_per_unit": "Costo por unidad",
    "size": "Tamaño", "style": "Estilo", "wire_range": "Rango de cable", "item": "Artículo",
    "quantity_per_unit": "Cantidad por unidad", "applies_to": "Aplica a", "enabled_by": "Activado por",
    "source": "Origen", "steps": "Pasos",
}


def result_text(text: str, field: str, lang: str) -> str:
    """A result's name, product or description in the language: the blank name and the sample's shipped words in
    either language read in this one; anything a person typed stays as typed."""
    if field == "name" and text in ("", *UNTITLED):
        return UNTITLED[lang == "es"]
    shipped = SAMPLE_WORDS.get(field)
    if shipped and text in shipped:
        return shipped[lang == "es"]
    return text

# The two methods, by key and by the name the method table gives them (the page's run.methods words).
METHODS = {"point_to_point": "Cableado punto a punto", "formboard": "Arnés en formboard",
           "Point-to-point wiring": "Cableado punto a punto", "Formboard harness": "Arnés en formboard"}

# Why a row was left out of the count (Counted.ignored_rows), shown after "ignored:".
REASONS = {"blank row": "fila en blanco", "no gauge": "sin calibre", "no devices": "sin dispositivos",
           "Qty is 0": "Qty es 0"}

# What a count's note says about where it came from.
DRIVER_NOTES = {
    "once per job": "una vez por trabajo",
    "legacy: distinct group cells, blank included": "reglas anteriores: celdas de grupo distintas, en blanco incluidas",
    "legacy: rows with a gauge": "reglas anteriores: filas con calibre",
    "legacy: distinct route lengths": "reglas anteriores: largos de ruta distintos",
    "legacy: 2 × wires + 1": "reglas anteriores: 2 × cables + 1",
    "legacy: distinct route lengths per gauge, read as inches":
        "reglas anteriores: largos de ruta distintos por calibre, leídos como pulgadas",
    "legacy: 0.4125 per inch of distinct length": "reglas anteriores: 0.4125 por pulgada de largo distinto",
    "no row is marked JUMPER and no estimate was typed":
        "ninguna fila está marcada JUMPER y no se escribió un estimado",
    "no level column, estimate or mounting layout": "sin columna Level, estimado ni distribución de montaje",
    "both wire ends, bare ends included": "las dos puntas de cada cable, puntas sin terminal incluidas",
    "the sum of Qty × (inside + outside)": "la suma de Qty × (dentro + fuera)",
}

# The rule behind each difference the legacy switch shows (calc.RULES), and its other fixed words.
RULES = {
    "Blank template rows are not data: blank rows and rows with no gauge, no devices or Qty 0 are ignored and listed; "
    "a blank Qty counts as 1.":
        "Las filas vacías de la plantilla no son datos: las filas en blanco y las filas sin calibre, sin dispositivos "
        "o con Qty 0 se ignoran y se listan; una Qty en blanco cuenta como 1.",
    "Bundles are distinct non-empty groups; blank template rows are not data.":
        "Los mazos son los grupos distintos que no están en blanco; las filas vacías de la plantilla no son datos.",
    "A sub-bundle is a branch to one device, any gauge: distinct (group, destination device) pairs, or the Sub-bundle "
    "column when filled.":
        "Un submazo es una rama hacia un dispositivo, de cualquier calibre: pares distintos de (grupo, dispositivo de "
        "destino), o la columna Sub-bundle cuando está llena.",
    "Jumpers are the sum of Qty of rows to JUMPER; the estimated count is used only when no row is marked.":
        "Los puentes son la suma de Qty de las filas hacia JUMPER; el conteo estimado se usa solo cuando ninguna "
        "fila está marcada.",
    "Elevations come from the Level column, else the estimated count, else the mounting layout.":
        "Las elevaciones salen de la columna Level; si no hay, del conteo estimado; si tampoco, de la distribución de "
        "montaje.",
    "Terminations are wire ends × Qty, bare ends included.":
        "Las terminaciones son puntas de cable × Qty, puntas sin terminal incluidas.",
    "Engineering minutes per cable foot scale with real route length.":
        "Los minutos de ingeniería por pie de cable siguen el largo real de la ruta.",
    "Tie wraps per sub-bundle: longest route in inches ÷ tie spacing, rounded up.":
        "Cinchos por submazo: la ruta más larga en pulgadas ÷ el espaciado de cinchos, redondeado hacia arriba.",
    "Grounds are rows to GND.": "Las tierras son las filas hacia GND.",
    "Devices are distinct device tags, JUMPER and GND left out.":
        "Los dispositivos son las etiquetas de dispositivo distintas, sin contar JUMPER ni GND.",
    "Hours per headcount week are the legal maximum for the plan year; the sheets used 45.":
        "Las horas por persona a la semana son el máximo legal del año del plan; las hojas usaban 45.",
    "Allowance applies once per line: a percent line uses minutes before allowance.":
        "La tolerancia se aplica una vez por línea: una línea de porcentaje usa los minutos antes de la tolerancia.",
    "Wire quantity comes from real route length: the sum of Qty × (inside + outside) × (1 + waste), per gauge.":
        "La cantidad de cable sale del largo real de la ruta: la suma de Qty × (dentro + fuera) × (1 + desperdicio), "
        "por calibre.",
    "Quick ramp-up never exceeds target.": "El arranque rápido nunca pasa de la meta.",
    "The sum of the differences above.": "La suma de las diferencias de arriba.",
}
LEGACY_ITEMS = {"percent lines, minutes": "líneas de porcentaje, minutos", "quick ramp-up": "arranque rápido",
                "total minutes": "minutos totales", "legacy run": "corrida con reglas anteriores"}
LEGACY_VALUES = {"uncapped": "sin tope", "capped at target": "con tope en la meta"}

# Why a new setting value can't replace the old (api.shape_problem).
SHAPE = {"the new value is not the same kind as the old": "el valor nuevo no es del mismo tipo que el anterior",
         "a number must be finite": "un número debe ser finito"}

# Whole messages that carry no value.
FIXED = {
    # access.py
    "Sign in first.": "Inicie sesión primero.",
    "Only an Admin manages accounts and the mode.": "Solo un Administrador administra las cuentas y el modo.",
    "Only a PowerUser or Admin changes settings.": "Solo un Usuario avanzado o un Administrador cambia los ajustes.",
    "A Reader views results; a Creator or above runs the calculation.":
        "Un Lector ve los resultados; un Creador o un rol mayor hace el cálculo.",
    # api.py
    "Wrong username or password.": "El usuario o la contraseña no son correctos.",
    "Team mode needs a first Admin account: a username and a password of at least 8 characters.":
        "El modo de equipo necesita una primera cuenta de Administrador: un usuario y una contraseña de al menos 8 "
        "caracteres.",
    "A username uses letters, digits, dot, dash or underscore, 64 characters at most.":
        "Un usuario lleva letras, dígitos, punto, guion o guion bajo, con 64 caracteres como máximo.",
    "That username is taken.": "Ese usuario ya existe.",
    "No such account.": "No existe esa cuenta.",
    "Team mode keeps at least one active Admin.": "El modo de equipo conserva al menos un Administrador activo.",
    "The public demo has no sign-in, accounts or team mode.":
        "La demostración pública no tiene inicio de sesión, cuentas ni modo de equipo.",
    "The public demo keeps its settings as they are: change a value for your own run only, under Changes for this run "
    "only on Calculate.":
        "La demostración pública conserva sus ajustes como están: cambie un valor solo para su propia corrida, en "
        "Cambios solo para esta corrida, en Calcular.",
    # sample.py
    "The run is no longer the sample: send it without the sample choice.":
        "La corrida ya no es la muestra: envíela sin la opción de muestra.",
    "Only a PowerUser or Admin changes a setting for one run; everyday users pick the labeling and cutting method, "
    "the crew and the units in the job.":
        "Solo un Usuario avanzado o un Administrador cambia un ajuste para una corrida; los demás usuarios eligen el "
        "método de etiquetado y de corte, la cuadrilla y las unidades del trabajo.",
    "The file is over 5 MB.": "El archivo pasa de 5 MB.",
    "The settings in use hold a value this calculation can't use, such as a zero or a missing entry. A PowerUser or "
    "Admin checks the settings that differ from the defaults.":
        "Los ajustes en uso tienen un valor que este cálculo no puede usar, como un cero o una entrada que falta. Un "
        "Usuario avanzado o un Administrador revisa los ajustes distintos de los valores por defecto.",
    "The uploaded file could not be read.": "No se pudo leer el archivo subido.",
    # main.py, the public demo's request limit per client
    "Too many requests from your address in one minute. Wait a minute and try again.":
        "Demasiadas solicitudes desde su dirección en un minuto. Espere un minuto y vuelva a intentarlo.",
    "No such result.": "No existe ese resultado.",
    "Export as csv, xlsx, pdf or json.": "Exporte como csv, xlsx, pdf o json.",
    # engine/wirelist.py
    "The wire list is empty.": "La lista de cables está vacía.",
    "The file is not a readable XLSX workbook.": "El archivo no es un libro XLSX que se pueda leer.",
    "The workbook expands to more than 50 MB.": "El libro se expande a más de 50 MB.",
    "The wire list could not be read as comma- or tab-separated text.":
        "La lista de cables no se pudo leer como texto separado por comas o por tabuladores.",
    # engine/drivers.py
    "No route length; counted as 0 ft.": "Sin largo de ruta; se cuenta como 0 ft.",
    "No elevation source: no Level column, no estimated count and no mounting layout for this product type; "
    "elevations counted as 0.":
        "Sin fuente de elevaciones: no hay columna Level, ni conteo estimado, ni distribución de montaje para este "
        "tipo de producto; las elevaciones se cuentan como 0.",
    # engine/calc.py
    "Experienced crew pace must be more than 0 % and at most 100 %.":
        "El ritmo de la cuadrilla con experiencia debe ser más de 0 % y como máximo 100 %.",
    "Units in this job must be a whole number, 1 or more.":
        "Las unidades en este trabajo deben ser un número entero, 1 o más.",
    "Wire waste for this product type is not set.": "Falta el desperdicio de cable para este tipo de producto.",
    "Demand (units per week) is not set.": "Falta la demanda (unidades por semana).",
    "Plan year is not set.": "Falta el año del plan.",
    "Allowance (PF&D) is not set.": "Falta la tolerancia (personal, fatiga y demora).",
    "The wire list has no wires to count.": "La lista de cables no tiene cables que contar.",
    "Automatic cutting picked on formboard: its kit-and-cut line stays manual until a split of kitting from cutting "
    "is given.":
        "Se eligió corte automático en formboard: su línea de kit y corte sigue como manual hasta que se dé la "
        "división entre el kit y el corte.",
}

_Q = r"(?P<v>'.*'|\".*\")"  # a value the engine quotes with repr()


def _minutes(groups: dict) -> str:
    return "minuto" if groups["n"] == "1" else "minutos"


# The wire list's columns as the Spanish page names them (frontend/src/locales/es.json wireGrid.columns, which a test
# holds equal), for the messages that name a column.
COLUMNS_ES = {"From device": "Dispositivo de origen", "To device": "Dispositivo de destino", "Gauge": "Calibre",
              "Qty": "Cantidad", "Route inside": "Ruta dentro", "Route outside": "Ruta fuera"}

# Messages with values, most specific first. A group named t_… is a setting, step, area, product type, method or
# stage name and is translated too; every other group is copied as it is. A Spanish text may be a function of the
# groups where a word depends on a value.
PATTERNS: list[tuple[re.Pattern, object]] = [(re.compile(p), es) for p, es in [
    # access.py
    (r"^Too many failed sign-ins for this username\. Try again in (?P<n>\d+) minutes\.$",
     lambda g: f"Demasiados intentos fallidos con este usuario. Vuelva a intentarlo en {g['n']} {_minutes(g)}."),
    # api.py
    (rf"^No setting named {_Q}\.$", "No hay ningún ajuste llamado {v}."),
    (rf"^Unknown source tag {_Q}\.$", "Etiqueta de fuente desconocida: {v}."),
    (r"^(?P<t_n>.+): the value must be from (?P<a>[\d.,]+) to (?P<b>[\d.,]+)\.$",
     "{t_n}: el valor debe estar entre {a} y {b}."),
    (r"^The public demo takes at most (?P<n>[\d,]+) different gauges and (?P<m>[\d,]+) different terminal codes in "
     r"one wire list\.$",
     "La demostración pública admite como máximo {n} calibres distintos y {m} códigos de terminal distintos en una "
     "lista de cables."),
    # main.py
    (r"^The request is over (?P<n>[\d.]+) MB\.$", "La solicitud pasa de {n} MB."),
    # engine/wirelist.py
    (r"^Row (?P<row>\d+): (?P<c>Qty|Route inside|Route outside) is not a number \((?P<v>.*)\)\.$",
     lambda g: f"Fila {g['row']}: la columna {COLUMNS_ES[g['c']]} no es un número ({g['v']})."),
    (r"^Row (?P<row>\d+): (?P<c>Qty|Route inside|Route outside) (?P<v>'.*') could be thousands or a decimal: write "
     r"(?P<a>\S+) for thousands or (?P<b>\S+) for a decimal\.$",
     lambda g: f"Fila {g['row']}: en la columna {COLUMNS_ES[g['c']]}, {g['v']} puede ser separador de miles o coma "
               f"decimal: escriba {g['a']} si son miles o {g['b']} si es decimal."),
    (r"^Row (?P<row>\d+): (?P<c>Route inside|Route outside) is below zero \((?P<v>.*)\)\.$",
     lambda g: f"Fila {g['row']}: la columna {COLUMNS_ES[g['c']]} es menor que cero ({g['v']})."),
    (rf"^Unknown length unit {_Q}: use ft or m\.$", "Unidad de longitud desconocida {v}: use ft o m."),
    (r"^The wire list has more than (?P<n>[\d,]+) lines\.$", "La lista de cables tiene más de {n} líneas."),
    (r"^The wire list has more than (?P<n>[\d,]+) lines, blank lines included\.$",
     "La lista de cables tiene más de {n} líneas, contando las líneas en blanco."),
    (r"^The wire list has no column for: (?P<v>.+)\.$",
     lambda g: "La lista de cables no tiene columna para: "
               + ", ".join(COLUMNS_ES.get(name, name) for name in g["v"].split(", ")) + "."),
    # engine/drivers.py
    (r"^Tie spacing for (?P<t_m>.+) is not set\.$", "Falta el espaciado de cinchos para {t_m}."),
    (r"^Rows (?P<a>\d+)–(?P<b>\d+) ignored as blank template rows\.$",
     "Filas {a} a {b} ignoradas como filas vacías de la plantilla."),
    (r"^Row (?P<row>\d+) ignored as a blank template row \((?P<t_r>.+)\)\.$",
     "Fila {row} ignorada como fila vacía de la plantilla ({t_r})."),
    (r"^No group; grouped as (?P<v>.+)\.$", "Sin grupo; agrupado como {v}."),
    (r"^per sub-bundle, longest route ÷ (?P<n>[\d.]+) in$", "por submazo, ruta más larga ÷ {n} in"),
    # engine/calc.py
    (rf"^The setting {_Q} is missing\.$", "Falta el ajuste {v}."),
    (rf"^Unknown ramp curve {_Q}\.$", "Curva de arranque desconocida: {v}."),
    (rf"^Unknown crew {_Q}\.$", "Cuadrilla desconocida: {v}."),
    (rf"^Unknown product type {_Q}\.$", "Tipo de producto desconocido: {v}."),
    (rf"^Unknown labeling method {_Q}\.$", "Método de etiquetado desconocido: {v}."),
    (rf"^Unknown cutting method {_Q}\.$", "Método de corte desconocido: {v}."),
    (r"^The setting Steps with a learning cushion names a step the method table does not have as a per-count line: "
     r"(?P<v>.+)\.$",
     "El ajuste Pasos con margen de aprendizaje nombra un paso que la tabla del método no tiene como línea por "
     "conteo: {v}."),
    (r"^Method per product type for (?P<t_p>.+) is not set\.$", "Falta el método para el tipo de producto {t_p}."),
    (r"^(?P<t_s>.+) minutes for (?P<t_p>.+) are not set\.$", "Faltan los minutos de {t_s} para {t_p}."),
    (r"^(?P<t_s>.+) minutes are not set\.$", "Faltan los minutos de {t_s}."),
    (rf"^(?P<t_s>.+): unknown stage {_Q}\.$", "{t_s}: etapa desconocida {v}."),
    (rf"^(?P<t_s>.+): no driver {_Q}\.$", "{t_s}: no hay un conteo llamado {v}."),
    (r"^(?P<t_s>.+): its base (?P<t_g>\w+) comes after it\.$", "{t_s}: su base ({t_g}) es una etapa posterior."),
    (r"^Gauge (?P<g>.+) AWG is not in the wire master\.$", "El calibre {g} AWG no está en el catálogo de cables."),
    (r"^Terminal code (?P<v>.+) is not in the terminal lookup\.$",
     "El código de terminal {v} no está en la tabla de terminales."),
    (r"^Row warnings not listed: (?P<n>[\d,]+)\.$", "Advertencias de filas que no se listan: {n}."),
    (r"^Shipped estimates in use, not measured values: (?P<t_l>.+)\.$",
     "Estimados de fábrica en uso, no valores medidos: {t_l}."),
    (r"^Legacy run not possible: (?P<t_x>.+)$", "No se puede hacer la corrida con reglas anteriores: {t_x}"),
    (r"^(?P<t_s>.+) is not set\.$", "Falta el valor de {t_s}."),
    # the result's legacy differences (calc.py)
    (r"^driver: (?P<t_d>\w+)$", "conteo: {t_d}"),
    (r"^hours per headcount week: (?P<t_a>.+)$", "horas por persona a la semana: {t_a}"),
    (r"^wire (?P<g>.+) AWG, ft$", "cable {g} AWG, ft"),
]]


@cache
def _names() -> dict[str, str]:
    """English name → Spanish, for every name a message can carry: settings, steps, areas, product types, methods,
    stages, tie sizes and counts."""
    from .exports import PRODUCTS_ES  # here, not at the top: exports is the heaviest module and may import this one

    out: dict[str, str] = {}
    for key, entry in seed_settings().items():
        out[entry["name"]] = SETTINGS[key][0]
    out.update(mathview.STEPS_ES)
    out.update(mathview.AREAS_ES)
    out.update(PRODUCTS_ES)
    out.update(METHODS)
    out.update({stage: names[1] for stage, names in mathview.STAGE_NAMES.items()})
    out.update({size: names[1] for size, names in mathview.SIZES.items()})
    out.update({key: names[1][0] for key, names in mathview.DRIVERS.items()})
    out.update(REASONS)
    return out


@cache
def _phrases() -> dict[str, str]:
    """English note or unit of a seeded setting → Spanish."""
    out: dict[str, str] = {}
    for key, entry in seed_settings().items():
        _, unit, note = SETTINGS[key]
        if entry.get("note"):
            out[entry["note"]] = note
        if entry.get("unit"):
            out.setdefault(entry["unit"], unit)
    return out


def term(text: str) -> str:
    """A name in Spanish, or as written when it is not one the app ships."""
    names = _names()
    if text in names:
        return names[text]
    parts = text.split(", ")  # a list of names (the shipped estimates in use)
    if len(parts) > 1 and all(p in names for p in parts):
        return ", ".join(names[p] for p in parts)
    return text


def _shape(text: str) -> str | None:
    """'{setting}: {key}: …: {problem}.' from a settings change the store can't take."""
    if not text.endswith("."):
        return None
    parts = text[:-1].split(": ")
    if len(parts) < 2 or parts[-1] not in SHAPE:
        return None
    return ": ".join([term(p) for p in parts[:-1]] + [SHAPE[parts[-1]]]) + "."


def say(text, lang: str):
    """The text in the asked language. English, anything that is not a text, and anything unknown come back as
    they are."""
    if lang != "es" or not isinstance(text, str):
        return text
    for table in (FIXED, RULES, DRIVER_NOTES, LEGACY_ITEMS, LEGACY_VALUES, SHAPE, _phrases()):
        if text in table:
            return table[text]
    shaped = _shape(text)
    if shaped:
        return shaped
    for pattern, es in PATTERNS:
        match = pattern.match(text)
        if not match:
            continue
        groups = {}
        for name, value in match.groupdict().items():
            if name == "t_x":
                groups[name] = say(value, lang)
            elif name.startswith("t_"):
                groups[name] = term(value)
            else:
                groups[name] = value
        return es(groups) if callable(es) else es.format(**groups)
    return term(text)


# The framework's own field checks (a value of the wrong shape), by the check's type. The field keeps its key, as the
# page shows it; an unknown check reads as an invalid value.
VALIDATION = {
    "missing": "falta",
    "string_type": "debe ser texto",
    "string_pattern_mismatch": "tiene un carácter que no se admite aquí (como un tabulador o un salto de línea)",
    "string_too_long": "admite como máximo {max_length} caracteres",
    "string_too_short": "necesita al menos {min_length} caracteres",
    "greater_than_equal": "debe ser {ge} o más",
    "greater_than": "debe ser mayor que {gt}",
    "less_than_equal": "debe ser {le} o menos",
    "less_than": "debe ser menor que {lt}",
    "int_type": "debe ser un número entero",
    "int_parsing": "debe ser un número entero",
    "int_from_float": "debe ser un número entero",
    "float_type": "debe ser un número",
    "float_parsing": "debe ser un número",
    "finite_number": "debe ser un número finito",
    "bool_type": "debe ser verdadero o falso",
    "bool_parsing": "debe ser verdadero o falso",
    "literal_error": "debe ser una de estas opciones: {expected}",
    "enum": "debe ser una de estas opciones: {expected}",
    "dict_type": "debe ser un objeto",
    "list_type": "debe ser una lista",
    "model_type": "debe ser un objeto",
    "json_invalid": "no es un JSON válido",
}


def field_problem(error: dict, lang: str) -> str:
    """The message of one field check in the page's language; English as the framework wrote it."""
    if lang != "es":
        return error["msg"]
    text = VALIDATION.get(error.get("type", ""), "el valor no es válido")
    try:
        return text.format(**(error.get("ctx") or {})).replace(" or ", " o ")
    except (KeyError, IndexError):
        return "el valor no es válido"


# A part name the engine writes when the settings' catalog does not have the part. A catalog's own names read in
# Spanish when they are the seed file's shipped names (mathview.MATERIALS_ES); a name that is not word for word a
# shipped one stays as typed.
PARTS = [
    (re.compile(r"^Wire, (?P<g>.+) AWG \(not in the wire master\)$"), "Cable, {g} AWG (no está en el catálogo de cables)"),
    (re.compile(r"^Terminal (?P<c>.+) \(not in the lookup\)$"), "Terminal {c} (no está en la tabla de terminales)"),
]


def part_name(name: str, lang: str) -> str:
    """A material line's name in the page's language when the engine wrote it or the seed file shipped it; any other
    catalog name as written."""
    if lang == "es":
        for pattern, es in PARTS:
            match = pattern.match(name)
            if match:
                return es.format(**match.groupdict())
    return mathview.material_name(name, lang)


def request_language(query_lang: str | None, page_lang: str | None = None) -> str:
    """The page asks for Spanish with ?lang=es (the run, result and export routes, and the settings save), and every
    call carries the page's language in its X-Page-Language header, so a sign-in or an account refusal reads in it
    too. The browser's own Accept-Language is not read: an English page stays English on a Spanish browser."""
    return "es" if (query_lang or page_lang) == "es" else "en"


def localize(view: dict, lang: str) -> dict:
    """A result view with every text the engine wrote in the language: warnings, ignored-row reasons, the counts'
    notes, the legacy differences, the names of the settings that differ from the defaults, the part names the
    engine writes for a part the catalog lacks, and the shipped catalog's names and units. A name or unit that is not
    word for word a shipped one stays as typed, as the math view shows it. The result's name, product and description
    read in the language when they are the blank name or the sample's shipped words. Nothing is changed in place (the view may hold the saved row's own result)."""
    out = dict(view)
    r = dict(view["result"])
    if "name" in view:
        out["name"] = result_text(view["name"], "name", lang)
    for field in ("product", "description"):
        if isinstance(r.get(field), str):
            r[field] = result_text(r[field], field, lang)
    if lang != "es":
        out["result"] = r
        return out
    out["differs_from_default"] = [d | {"name": say(d["name"], lang)} for d in view.get("differs_from_default", [])]
    r["warnings"] = [w | {"message": say(w["message"], lang)} for w in r.get("warnings", [])]
    r["material"] = [m | {"item": part_name(m["item"], lang)}
                     | ({"unit": mathview.material_unit(m["unit"], lang)} if "unit" in m else {})
                     for m in r.get("material", [])]
    r["ignored_rows"] = [g | {"reason": say(g["reason"], lang)} for g in r.get("ignored_rows", [])]
    r["drivers"] = {k: d | {"note": say(d.get("note", ""), lang)} for k, d in r.get("drivers", {}).items()}
    r["legacy_differences"] = [d | {"item": say(d["item"], lang), "rule": say(d["rule"], lang),
                                    "legacy": say(d["legacy"], lang), "corrected": say(d["corrected"], lang)}
                               for d in r.get("legacy_differences", [])]
    out["result"] = r
    return out
