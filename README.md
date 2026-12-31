# Panel harness calculator

[English](#panel-harness-calculator) · [Español](#español)

**Can my crew build N units this week?** Paste a control panel's wire list, say how many units you need this week and
how many people work each shop area, and the calculator answers yes, with the units a week to spare, or no, with the
units a week short, at the area that limits the week. It is made for supervisors and line leaders first; planners,
engineers and costing staff get the full detail behind the same answer: work minutes per unit, capacity per area, the
headcount a demand needs through the ramp-up, and the wire, terminals, tie wraps and consumables per unit. It fits a
shop that builds control panels by point-to-point wiring or as a harness on a formboard.

## Try it online

The public demo is live at https://panel-harness-calculator.onrender.com. It opens on a sample
order, a 500-wire control cabinet. The first open after a quiet spell takes about a minute while the free host wakes
up. Each browser sees only its own runs, kept only until the free host, whose disk is wiped, sleeps, restarts or
redeploys, and the demo keeps up to your last 50 runs. On screen, the demo's line reads
"Public demo: nothing is kept. Run and export as many times as you like.";
a short second line under it adds that what you type goes to the demo's server and other visitors don't see it.

![The "This week" screen of the public demo, with its sample order](docs/screenshots/demo-this-week-en.png)

## What you get

- **The quick first screen, This week**: "Can my crew build N units this week?" from the job's wire list, units this
  week and people in each shop area; the answer is yes or no, with the units to spare or short.
- **The full planner, Calculate**, one tap away (**Open the full planner**): material, work lines, ramp-up by week,
  warnings, saving and exports.
- **Exports** of a saved result: a PDF report, an XLSX workbook with live formulas, a CSV, and a JSON hand-off file for
  another app, which carries minutes, quantities and the capacity answer, never a rate or a cost.
- **English and Spanish**, switchable on screen, reports included.
- **Solo or team mode.** Solo needs no sign-in (you are Admin). Team mode signs in with four roles: Reader, Creator,
  PowerUser and Admin; Creator and Reader never see a rate or a cost, on screen or in an export.

## How it works

- **Results show their math.** Each formula names every value and puts every group in parentheses, then repeats with
  the run's numbers; long formulas are split into named steps.
- **Each line of the result's tables shows its source**: counted from the wire list, a table, a default, derived,
  typed in or estimated; and the result lists each value a blank field took from the defaults.
- **Built on published methods** and long floor experience, checked against a published study of control cabinet
  manufacturing and a published estimating guide; the in-app User Guide explains each method with a worked example
  that is also a test.
- **Defaults are a starting point**, not "the right" values: a PowerUser or Admin tunes the time standards, hours,
  efficiency, ramp-up, waste and parts to their own shop. Rates and prices ship as flat round placeholders ($12 an
  hour; $0.10 a foot of wire or a piece for terminals and tie wraps; $1 to $10 for the consumables).
- **Figures are fair, directionally correct estimates** for planning and BOM usage, not an exact quote.

## Run it on your computer

It runs on your own machine: a FastAPI backend with one SQLite file, and a page in your browser. Nothing leaves the
machine, as far as the backend's code paths and dependencies show (`SPEC.md` › *Where data goes*).

### Install

You need Node.js, at a version `frontend/package.json` allows, and uv 0.13.5.

```sh
cd backend
uv venv .venv
uv pip install --python .venv/bin/python -r requirements-dev.txt

cd ../frontend
npm ci
npm run test:browser-install
```

`uv venv` uses the Python version in `backend/.python-version`, and downloads it if needed. The browser for the tests
goes inside `frontend/node_modules`. To run the app without its tests, `backend/requirements.txt` is enough, and
`npm run test:browser-install` can be skipped.

### Run

```sh
cd frontend
npm run build
npm run backend
```

Then open http://127.0.0.1:8714. While working on the page, keep that backend running and start the page in a second
terminal; it opens on http://127.0.0.1:5714 and sends `/api` to the backend:

```sh
cd frontend
npm run dev
```

The backend uses 8714 and the page 5714 (`BACKEND_PORT` and `FRONTEND_PORT`, defaults in `.env.example`). To change
them, copy `.env.example` to `.env` at the repository's top and edit it. A variable set in your shell wins over
`.env`. `npm run dev` stops if its port is taken, instead of moving to another one.

### First run

1. The app opens on **This week** with the sample cabinet, which carries its own method (point-to-point) for its run
   only, so it answers at once.
2. **Start my own wire list**, then paste `examples/example-wire-list.csv` (or choose the file). A job of your own
   needs its product type's method, and there is no default method: as the solo Admin, pick **Formboard harness** or
   **Point-to-point** on the full planner, or under **Settings** › **Method per product type**; that saves a settings
   version.
3. On **Calculate**, with the inputs of the User Guide's example under *How the minutes are worked out*, the answer is
   224.9944 minutes per unit, with the Formboard area as the limit. **Save** keeps the run; the exports are under it.

### Test

```sh
cd backend
.venv/bin/python -m pytest

cd ../frontend
npm run typecheck
npm test
npm run test:e2e
```

`npm run test:e2e` first installs the test browser inside `frontend/node_modules` if it is not there yet, then builds
the page, starts the real backend on a fresh SQLite file and drives the page in a browser, so `npm ci` then
`npm run test:e2e` works on a fresh clone. It needs two ports free: the backend's port (8714) and the next one (8715),
where it starts the public demo's backend; stop your own backend first. When LibreOffice is installed, the backend
tests also recalculate an XLSX export in it and check every formula against the page's figure.

## For developers

What it does, the rules behind each number and the acceptance criteria are in [`SPEC.md`](SPEC.md). It follows the
calculator conventions note v1.4 ([`docs/CONVENTIONS.md`](docs/CONVENTIONS.md)), shared with three sibling calculators;
the decisions it is built on are in [`docs/SETTLED.md`](docs/SETTLED.md).

### Where data is kept, solo and team, host names

The backend serves the built page and the API together, and keeps its settings, accounts and saved results in
`backend/data/calculator.db` (not committed); `CALCULATOR_DATABASE_URL` points it at another SQLite file, for example
`sqlite:////tmp/try.db`. Saved results are add-only, each with its settings version and every value that differs from
the default; every settings change makes a new version, and its change note shows only to PowerUser and Admin, since a
note may name a rate. Solo mode, the default, has no sign-in, so run it only on a machine you alone use. In team mode,
five failed sign-ins for one username in 15 minutes make that username wait, and a sign-in lasts 12 hours. Started as
*Run* starts it, the server listens on 127.0.0.1 and answers to the names `127.0.0.1` and `localhost` alone, so a web
page that points another name at your machine is refused; the public demo's start command (below) binds every address
(0.0.0.0) behind the host's HTTPS proxy and also answers the demo's own host names. Requests over 12 MB, wire lists
over 20,000 filled lines or with a filled line past their 100,000th line (blank lines counted; past it, the first blank
line ends the list) and XLSX files that expand past 50 MB are refused.

### Wire list

One row per wire or wire group; CSV, XLSX or pasted text. Columns: From device, From point, From terminal type, To
device, To point, To terminal type, Gauge (required), Color, Qty (default 1), Route inside, Route outside (feet, or
meters with the run's length switch), Group, Sub-bundle, Level. To device `JUMPER` marks a jumper, `GND` a ground;
terminal type `BARE` draws no terminal. In corrected mode, blank rows and rows with no gauge, no devices or a Qty of 0
are listed as ignored, not counted; a blank Qty counts as 1. The legacy switch counts them as the old workbooks did.
On both screens the list shows as an editable grid: paste a whole list or a block of cells copied from a spreadsheet,
type in any cell, add or remove rows. A cell the run can't read, or that leaves its row out, shows red and is named
under the grid; a changed list goes to the run as the grid's text, the same rows with the changed cells changed.

### Exports and the JSON hand-off file

The PDF has a cover with one line per answer, linked to sections that each stand alone with their question,
conditions, answer, chart and math, then the full tables; the XLSX's math, sentences, chart data and tables are live
formulas on named cells. The hand-off file (shape set by the conventions note v1.4, format version 2) carries
minutes, quantities and the run's capacity answer, never a rate or a cost, whoever exports it: `format_version`,
`conventions_version`, `calculator`, `app_version`, `purpose`, `created_at`, `settings_version`; `order` (the run's
name, the demand and its unit); `work_lines` (`area`, `step`, `resource`, `driver`, `count`, `minutes_per_unit`,
`minutes`, `source`); `material_lines` (`item`, `unit`, `quantity`, `waste_percent`, `source`); `capacity` (below);
and `flags` (the run's warnings by row, the values that are estimates, the legacy switch when on, any one-run setting
changes, the experienced crew when picked, and each default used).

The `capacity` block is the answer the result already shows, copied, not worked out again: `unit` (panels);
`units_per_week`, the units a week the limiting area can build at the target efficiency, after the ramp (the answer
card's figure); `limiting_area`,
`limiting_area_people` (people assigned there) and `limiting_area_people_needed` (people the demand needs there at the
target efficiency, rounded up to a tenth); `target_efficiency_percent` (the shop areas' efficiency; Engineering works at its standard,
100 %); `areas`, one entry per area with `area`, `people`, `hours_per_person_week`, `units_per_week` and
`people_needed`; `engineering_minutes_per_job` (the job's engineering minutes, done once) and `units_in_job` (the units
that share them). A figure the run has no people for is `null`. The block is there for a core app, such as ALB-SAM, to compare its plan
with; a core app runs without it, and the calculator stays an optional add-on. Once a core app has taken in a
calculator's data, its own answer takes precedence, and with variables or cases the calculator does not have it may
differ from this one; that does not make the calculator wrong (the owner's rule of
Dec 31, conventions note section 6).
[`examples/example-handoff.json`](examples/example-handoff.json) is the file for the worked example.

### The private check and the pre-push scan

The owner keeps four known-answer cases from his own workbooks and a time study outside this repository; the same
engine runs on them and reports each case as pass or fail without printing the private figures:

```sh
cd backend
PRIVATE_CHECK_DIR=/path/to/private/folder .venv/bin/python scripts/private_check.py
```

Before a push, the pre-push scan looks for the owner's private word list (kept in that folder) in every file the push
would publish, the branch name, the commit messages and the pull request text, and names only the line of each hit:

```sh
PRIVATE_CHECK_DIR=/path/to/private/folder backend/.venv/bin/python backend/scripts/prepush_scan.py \
  --commits origin/main..HEAD --text /path/to/pr-text.md
```

### Adding or changing a dependency

`DOCS-SOURCES.md` lists every direct dependency with the version it was checked at and its official docs. A change
that adds, removes or moves a dependency to a new major version updates its row in the same change: `npm test` fails
until it does.

### Updating the Python pins

`backend/requirements.txt` and `backend/requirements-dev.txt` are generated from the two `.in` files with uv 0.13.5,
with a two-week cutoff:

```sh
cd backend
# On Linux: CUTOFF="$(date -u -d '14 days ago' +%Y-%m-%dT%H:%M:%SZ)"
CUTOFF="$(date -u -v-14d +%Y-%m-%dT%H:%M:%SZ)"
uv pip compile requirements.in --python-version 3.13 --exclude-newer "$CUTOFF" -o requirements.txt
uv pip compile requirements-dev.in --python-version 3.13 --exclude-newer "$CUTOFF" -o requirements-dev.txt
```

### Public demo

One switch, off unless `CALCULATOR_DEMO=1`, puts the app online as a public demo, for example as a Render web service:
each browser is its own anonymous visitor, a PowerUser, by a cookie, with no sign-in, no team mode and no saving of
settings (a value changes for that visitor's run only). `SPEC.md` D37 has the whole list. Its limits: up to each
visitor's last 50 runs and 5,000 in all are kept, a request takes up to 2 MB, one address up to 300 live previews and,
apart from them, 60 saved runs or exports a minute, a wire list up to 500 different gauges and 500 terminal codes, a
one-run change of Ramp weeks from 1 to 52, a result keeps its first 200 row warnings and counts the rest, and two lists
or PDF/XLSX exports run at once.

| Variable | Value |
|---|---|
| `CALCULATOR_DEMO` | `1` turns the demo on |
| `CALCULATOR_ALLOWED_HOSTS` | the demo's own host names, comma separated (`127.0.0.1` and `localhost` always answer) |
| `CALCULATOR_DATABASE_URL` | optional; without it, `backend/data/calculator.db` |
| `PYTHON_VERSION` | `3.13.17` (Render) |
| `NODE_VERSION` | a version the `engines` of `frontend/package.json` allow: `^22.22.2`, `^24.15.0` or `>=26.0.0` (Render) |

Build command:

```sh
cd frontend && npm ci && npm run build && cd ../backend && pip install -r requirements.txt
```

Start command (it listens on every address, behind the host's HTTPS proxy, and takes at most 20 connections at once):

```sh
cd backend && python -m uvicorn --factory app.main:create_app --host 0.0.0.0 --port $PORT --forwarded-allow-ips '*' --limit-concurrency 20
```

### Credits

Fonts: Archivo and Source Sans 3, SIL Open Font License 1.1; their licence texts are in `backend/app/fonts/`. Icons:
Tabler Icons, MIT License (`backend/app/icons/Tabler-LICENSE.txt`), and Phosphor Icons, MIT License, the fallback set
for an icon Tabler lacks (the `@phosphor-icons/vue` package).

## Licence and author

MIT, copyright Manuel Campos. See [`LICENSE`](LICENSE). Made by Manuel Campos for the manufacturing industry.

## Español

**¿Puede mi cuadrilla armar N unidades esta semana?** Pegue la lista de cables de un tablero de control, diga cuántas
unidades necesita esta semana y cuántas personas trabajan en cada área del taller, y la calculadora responde que sí,
con las unidades por semana que sobran, o que no, con las que faltan, en el área que limita la semana. Está hecha
primero para supervisores y líderes de línea; planeadores, ingenieros y el personal de costos tienen el detalle
completo detrás de la misma respuesta: minutos de trabajo por unidad, capacidad por área, las personas que pide una
demanda durante el arranque, y el cable, las terminales, los cinchos y los consumibles por unidad. Sirve a un taller
que arma tableros de control con cableado punto a punto o con un arnés en formboard.

### Pruébela en línea

La demostración pública está en línea en https://panel-harness-calculator.onrender.com. Abre con un
pedido de muestra, un gabinete de control de 500 cables. La primera vez que se abre tras un rato sin uso tarda cerca de
un minuto, mientras despierta el servidor gratuito. Cada navegador ve solo sus propias corridas, que se guardan solo
hasta que el servidor gratuito, cuyo disco se borra, se duerma, se reinicie o se vuelva a desplegar, y la demostración
guarda hasta sus últimas 50 corridas (5,000 en total). Acepta solicitudes de hasta 2 MB; desde una dirección, hasta 300
vistas previas por minuto y, aparte de ellas, hasta 60 corridas guardadas o exportaciones por minuto; listas con hasta
500 calibres y 500 códigos de terminal distintos, y un cambio de una sola corrida de Semanas de arranque de 1 a 52. Un
resultado guarda sus primeras 200 advertencias de filas y cuenta las demás, y la demostración procesa dos listas o
exportaciones PDF/XLSX a la vez. En pantalla, la línea de la demostración dice «Demostración pública: no se guarda nada. Calcule y exporte cuantas veces quiera.»; una
segunda línea corta, bajo ella, añade que lo que escriba se envía al servidor de la demostración y que otros
visitantes no lo ven.

![La pantalla "Esta semana" de la demostración pública, con su pedido de muestra](docs/screenshots/demo-this-week-es.png)

### Lo que ofrece

- **La primera pantalla rápida, Esta semana**: "¿Puede mi cuadrilla armar N unidades esta semana?" con la lista de
  cables del trabajo, las unidades esta semana y las personas en cada área del taller; la respuesta es sí o no, con
  las unidades que sobran o que faltan.
- **El planeador completo, Calcular**, a un toque (**Abrir el planeador completo**): material, líneas de trabajo,
  arranque por semana, advertencias, guardado y exportaciones.
- **Exportaciones** de un resultado guardado: un informe PDF, un libro XLSX con fórmulas vivas, un CSV y un archivo de
  entrega JSON para otra aplicación, que lleva minutos, cantidades y la respuesta de capacidad, nunca una tarifa ni un
  costo.
- **Inglés y español**, a elegir en pantalla, informes incluidos.
- **Modo individual o de equipo.** El individual no pide inicio de sesión (usted es Administrador). El de equipo inicia
  sesión con cuatro roles: Lector, Creador, Usuario avanzado y Administrador; Creador y Lector nunca ven una tarifa ni
  un costo, ni en pantalla ni en una exportación.

### Cómo funciona

- **Los resultados muestran su cálculo.** Cada fórmula nombra cada valor y pone cada grupo entre paréntesis, y luego se
  repite con los números de la corrida; las fórmulas largas se dividen en pasos con nombre.
- **Cada línea de las tablas del resultado muestra su fuente**: contado de la lista de cables, una tabla, un valor por
  defecto, derivado, capturado o estimado; y el resultado lista cada valor que un campo en blanco tomó por defecto.
- **Se basa en métodos publicados**, comparados con un estudio publicado sobre la fabricación de gabinetes de control
  y una guía de estimación publicada, y en una larga experiencia de piso. La Guía de uso dentro de la aplicación
  explica cada método con un ejemplo resuelto, y cada uno de esos ejemplos es también una prueba.
- **Los valores por defecto son un punto de partida**, no "los correctos": un Usuario avanzado o un Administrador
  ajusta los tiempos estándar, las horas, la eficiencia, el arranque, el desperdicio y las partes a su taller. Las
  tarifas y los precios vienen como marcadores redondos ($12 la hora; $0.10 el pie de cable o la pieza de terminales
  y cinchos; de $1 a $10 los consumibles).
- **Las cifras son estimaciones justas y en la dirección correcta** para planear y para el uso de materiales, no una
  cotización exacta.

### Úsela en su computadora

Corre en su propia máquina: un backend FastAPI con un archivo SQLite y una página en su navegador. Instale, corra y
pruebe con los comandos de [Install](#install), [Run](#run) y [Test](#test) (necesita Node.js y uv 0.13.5) y abra
http://127.0.0.1:8714. Abre en **Esta semana** con la muestra, que responde de inmediato; para un trabajo suyo, elija
el método de su tipo de producto en el planeador completo. Los detalles técnicos (dónde se guardan los datos, los
nombres de host, el archivo de entrega, la demostración pública y sus comandos para Render) están en
[For developers](#for-developers).

### El archivo de entrega

El archivo de entrega JSON (nota de convenciones v1.4, formato 2) lleva, además de las líneas de trabajo y de
material, el bloque `capacity`: la respuesta de capacidad que el resultado ya muestra, copiada y no calculada de nuevo.
Lleva las unidades por semana del área que limita (`units_per_week`, la cifra de la tarjeta de respuesta), esa área
(`limiting_area`) con sus personas asignadas y las que pide la demanda, la eficiencia meta, cada área con sus personas,
sus horas por persona a la semana, sus unidades por semana y las personas que necesita, y los minutos de ingeniería
del trabajo (una sola vez) con las unidades que los comparten. No lleva tarifas ni costos. Los nombres de los campos
están en [Exports and the JSON hand-off file](#exports-and-the-json-hand-off-file). El bloque es para que una aplicación
central, como ALB-SAM, compare su plan con él; una aplicación central funciona sin él, y la calculadora sigue siendo
un complemento opcional. Una vez que una aplicación central toma los datos de una calculadora, su propia respuesta
tiene prioridad, y con variables o casos que la calculadora no tiene puede dar otro resultado; eso no hace que la
calculadora esté mal
(la regla del autor, del 31 de diciembre, en la sección 6 de la nota de convenciones).

### Licencia y autor

MIT, copyright Manuel Campos. Vea [`LICENSE`](LICENSE). Hecho por Manuel Campos para la industria manufacturera.
