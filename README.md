# Panel harness calculator

Turns a control panel's wire list into work minutes, capacity per area and material per panel, in minutes instead of a
day of counting rows. It serves two uses: BOM usage (wire per gauge, terminals, tie wraps and consumables per panel)
and capacity planning (how many panels per week and per hour each area can build, and the headcount a weekly demand
needs through the ramp-up). It is a realistic estimate with configurable defaults, not an exact quote.

It runs on your own machine: a FastAPI backend with one SQLite file, and a page in your browser. Nothing leaves the
machine, as far as the backend's code paths and dependencies show (`SPEC.md` › *Where data goes*).

What it does, the rules behind each number and the acceptance criteria are in [`SPEC.md`](SPEC.md). It follows the
calculator conventions note v1.3 ([`docs/CONVENTIONS.md`](docs/CONVENTIONS.md)), which sets the rules it shares with
three sibling calculators; the decisions it is built on are listed in [`docs/SETTLED.md`](docs/SETTLED.md).

## How it works

- **Two ways of building.** Point-to-point wiring on racks, panels and doors, or a laced harness built on a formboard
  and then mounted. A PowerUser or Admin sets the method per product type; a run stops until it is set.
- **Every work line** is driver count × minutes per occurrence × (1 + allowance), counted from the wire list: wires,
  bundles, sub-bundles, jumpers, grounds, elevations, terminations, route length and tie wraps.
- **Capacity by area** (Engineering, Formboard area, Panel area): hours per panel = minutes ÷ 60 ÷ target efficiency on
  the shop floor; panels per week = headcount × hours per person-week ÷ hours per panel. The area with the fewest
  panels per week is named as the limit. The hours behind each figure show as working detail.
- **Hours per person-week** default to Mexico's legal maximum for the plan year: 48 in 2026, 46 in 2027, 44 in 2028,
  42 in 2029 and 40 in 2030 ([Pérez-Llorca, *Nota jurídica: reforma laboral 2026*](https://www.perezllorca.com/wp-content/uploads/2026/04/Nota-Juridica-Reforma-Laboral-2026.pdf),
  retrieved 2026-12-16; the decree was published in the DOF and took effect on 1 May 2026,
  [Deloitte](https://www.deloitte.com/latam/es/services/legal/perspectives/se-publica-en-el-dof-la-reforma-a-la-ley-federal-del-trabajo-sobre-la-reduccion-de-la-jornada-laboral.html),
  retrieved 2026-12-16). A configurator can set a lower figure per area.
- **Ramp-up** by week, on four curves (linear, slow, quick capped at the target, none), on the shop floor only.
- **Two tiers.** Creator and Reader accounts enter jobs and read capacity and material; they never see a rate or a
  cost, on screen or in an export. PowerUser and Admin set everything else. Solo mode needs no sign-in (you are
  Admin); team mode signs in with the four roles.
- **Saved results** are add-only, each with the settings version it used and every value that differs from the
  default. Every settings change makes a new version.
- **Only the wire list is required.** Every blank field takes the "Defaults for a run" setting, and the result names
  each value that came from there. The answer, units a week at the limiting area, updates while you type; nothing is
  saved until you press Save.
- **A sample to start from.** The page opens on a 500-wire control cabinet (`examples/sample-control-cabinet.csv`),
  shaped like the average cabinet in a published study of control cabinet manufacturing; its devices, gauges,
  lengths and terminals are made up.
- **The math behind every number.** Each formula names every value and brackets every group, then repeats with the
  run's numbers; long formulas are split into named steps. Numbers carry full precision and round only for display,
  so the page, the math and the exports agree to the last digit shown.
- **Exports:** a PDF report (a cover with one line per answer, linked to sections that each stand alone with their
  question, conditions, answer, chart and math, then the full tables), an XLSX workbook whose math, sentences, chart
  data and tables are live formulas on named cells, a CSV, and a JSON hand-off file for another app (below).

Rates and prices ship as flat placeholders ($12/h; $0.10 a piece) for a configurator to replace. Time standards are
averages, in minutes per occurrence. The User Guide inside the app shows each formula with a worked example, each
example checked by a test, and has a part only PowerUser and Admin see.

## Install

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

## Run

```sh
cd frontend
npm run build
npm run backend
```

Then open http://127.0.0.1:8714. The backend serves the built page and the API together, and keeps its settings,
accounts and saved results in `backend/data/calculator.db` (not committed). Set `CALCULATOR_DATABASE_URL` to use
another SQLite file, for example `sqlite:////tmp/try.db`.

While working on the page, keep that backend running and start the page in a second terminal; it opens on
http://127.0.0.1:5714 and sends `/api` to the backend:

```sh
cd frontend
npm run dev
```

### First run

1. Open **Run**. It shows the sample cabinet and stops, because no product type has a method yet: there is no default
   method. As the solo Admin, pick **Formboard harness** or **Point-to-point** right there; that saves settings
   version 2. (You can also set every product type under **Settings** › **Method per product type**.)
2. The answer appears: units a week at the limiting area, with the defaults it used. Press **Start my own** and paste
   `examples/example-wire-list.csv` (or choose the file) to try the small made-up list.
3. With the inputs in the User Guide's first worked example, the answer is 224.9944 minutes per unit, and the
   Formboard area is the limit. **Save** keeps the run; the exports are under the answer.

## Ports

The backend uses 8714 and the page 5714 (`BACKEND_PORT` and `FRONTEND_PORT`, defaults in `.env.example`). To change
them, copy `.env.example` to `.env` at the repository's top and edit it. A variable set in your shell wins over
`.env`. `npm run dev` stops if its port is taken, instead of moving to another one.

## Security

Started as the Run section starts it, the server listens on 127.0.0.1 only and answers only to the names `127.0.0.1`
and `localhost`, so a web page that points another name at your machine is refused. The public demo's start command
(below) binds every address (0.0.0.0) behind the host's HTTPS proxy and also answers the demo's own host names. In solo
mode there is no sign-in, so run solo mode only on a machine you alone use. In team mode, five failed sign-ins for one username in 15 minutes make that username wait, and a
sign-in lasts 12 hours. Requests over 12 MB, wire lists over 20,000 lines and XLSX files that expand past 50 MB are
refused. Change notes on settings versions are shown only to PowerUser and Admin, since a note may name a rate.

## Public demo

One switch puts the app online as a public demo, for example as a Render web service. It is off unless
`CALCULATOR_DEMO=1`. On, each browser is its own anonymous visitor, a PowerUser, by a cookie; there is no sign-in, no
team mode and no saving of settings (a value changes for that visitor's run only); what a visitor types is not shown
to other visitors, and on a host whose disk does not persist it is kept only until that disk is lost (Render's free
web services lose it on sleep, restart and redeploy). `SPEC.md` D37 has the whole list.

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

Start command (it listens on every address, behind the host's HTTPS proxy):

```sh
cd backend && python -m uvicorn --factory app.main:create_app --host 0.0.0.0 --port $PORT --forwarded-allow-ips '*'
```

## Wire list

One row per wire or wire group; CSV, XLSX or pasted text. Columns: From device, From point, From terminal type, To
device, To point, To terminal type, Gauge (required), Color, Qty (default 1), Route inside, Route outside (feet, or
meters with the run's length switch), Group, Sub-bundle, Level. To device `JUMPER` marks a jumper, `GND` a ground;
terminal type `BARE` draws no terminal. In corrected mode, blank rows and rows with no gauge, no devices or a Qty of 0 are
listed as ignored, not counted; a blank Qty counts as 1. The legacy switch counts them as the old workbooks did.

## The JSON hand-off file

Shape set by the calculator conventions note v1.1, format version 1. It carries minutes and quantities only, never a rate or a
cost, whoever exports it.

- `format_version`, `conventions_version`, `calculator`, `app_version`, `purpose`, `created_at`, `settings_version`
- `order`: the run's name, the demand and its unit
- `work_lines`: one per work line, with `area`, `step`, `resource`, `driver`, `count`, `minutes_per_unit`, `minutes`
  and `source`
- `material_lines`: one per item, with `item`, `unit`, `quantity`, `waste_percent` and `source`
- `flags`: the run's warnings by row, the values that are estimates, the legacy switch when on, any one-run setting
  changes, the experienced crew when picked, and the job's engineering minutes with the units that share them

[`examples/example-handoff.json`](examples/example-handoff.json) is the file for the worked example.

## Test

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
`npm run test:e2e` works on a fresh clone. It needs the backend's port free: stop your own backend first. When
LibreOffice is installed, the backend tests also recalculate an XLSX export in it and check every formula against the
page's figure.

## The private check

The owner keeps four known-answer cases from his own workbooks and a time study outside this repository. The same
engine runs on them:

```sh
cd backend
PRIVATE_CHECK_DIR=/path/to/private/folder .venv/bin/python scripts/private_check.py
```

It reports each case as pass or fail and never prints the private figures. Before a push, the pre-push scan looks for
the owner's private word list (kept in that folder) in every file the push would publish, the branch name, the commit
messages and the pull request text, and names only the line of each hit:

```sh
PRIVATE_CHECK_DIR=/path/to/private/folder backend/.venv/bin/python backend/scripts/prepush_scan.py \
  --commits origin/main..HEAD --text /path/to/pr-text.md
```

## Adding or changing a dependency

`DOCS-SOURCES.md` lists every direct dependency with the version it was checked at and its official docs. A change
that adds, removes or moves a dependency to a new major version updates its row in the same change: `npm test` fails
until it does.

## Updating the Python pins

`backend/requirements.txt` and `backend/requirements-dev.txt` are generated from the two `.in` files with uv 0.13.5,
with a two-week cutoff:

```sh
cd backend
# On Linux: CUTOFF="$(date -u -d '14 days ago' +%Y-%m-%dT%H:%M:%SZ)"
CUTOFF="$(date -u -v-14d +%Y-%m-%dT%H:%M:%SZ)"
uv pip compile requirements.in --python-version 3.13 --exclude-newer "$CUTOFF" -o requirements.txt
uv pip compile requirements-dev.in --python-version 3.13 --exclude-newer "$CUTOFF" -o requirements-dev.txt
```

## Credits

- Fonts: Archivo and Source Sans 3, SIL Open Font License 1.1. Their licence texts are in `backend/app/fonts/`.
- Icons: Tabler Icons, MIT License (`backend/app/icons/Tabler-LICENSE.txt`), and Phosphor Icons, MIT License, the
  fallback set for an icon Tabler lacks (the `@phosphor-icons/vue` package).

## Licence

MIT, copyright Manuel Campos. See [`LICENSE`](LICENSE).
