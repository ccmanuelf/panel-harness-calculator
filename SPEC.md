# SPEC — Panel harness calculator

**Status:** approved (2026-12-16, the owner's spec, revision 22, and the calculator conventions note v1.1, both
approved by the owner on 2026-12-16; this file restates them for the public repository, with every value in generic
names)

Provenance: 【M】 the owner said it · 【C】 an agent's inference, removable while a draft. The marks stay when the SPEC
is published.

## Problem

Estimating what one control panel's wiring takes (engineering, building and mounting the harness, and the wire,
terminals and tie wraps it uses) means a day of counting rows in a wire list by hand. 【M】 The calculator turns a
wire list into labor and material, by area, in minutes. It is a realistic estimate with configurable defaults, not an
exact quote: in the owner's words, "not intended to be perfect, exact neither the whole truth but a very good approach
for realistic estimates as long as these are flexible to be configurable, starting by good default values."

## Who it is for (enterprise)

【M】 Two uses, and every output belongs to one: BOM usage (wire, terminals, tie wraps and consumables per panel) and
capacity planning (units per week and per hour each area can build, and the headcount demand needs through the
ramp-up). Cost (hours × rates) is a by-product for the people who own rates.

【M】 Two tiers of users, on the layout builder's account roles:

| | Everyday user | Configurator |
|---|---|---|
| Account roles | Creator (enters jobs), Reader (views them) | PowerUser, Admin (Admin also manages accounts) |
| Enters | Wire list, panel or product and description (named, never calculated with), product type, demand, plan year, headcount, estimated elevations and jumpers, labeling and cutting method, crew (learning or experienced), units in this job | Every setting, the master data, the method per product type and the legacy switch |
| Sees | Units per week and per hour by area, headcount, the hours behind them, ramp-up, material, warnings, settings read-only | Everything, including rates and cost per line |

Two ways to run: solo (no sign-in; the one person is Admin) and team (sign-in; the four roles).

## Scenarios

### S1 — A run before the method is set
Given a fresh install, when anyone runs a job of their own, then the run stops with "Method per product type for
<type> is not set." and nothing is saved. 【M】 There is no single default method. The sample, while untouched,
carries its own method (D32), so it answers.

### S2 — A configurator sets the method
Given a PowerUser or Admin, when they save a setting, then a new settings version is recorded with who and when, and
later runs record that version.

### S3 — A job run
Given a wire list (CSV, XLSX or pasted), a product type, demand in units per week, a plan year and the run choices,
when the user calculates, then the result is saved add-only and shows units per week and per hour by area, the limiting
area, headcount needed, every work line with its driver and source, the material list, the ramp-up and warnings by row.

### S4 — Everyday users and cost
Given a Creator or Reader, then no rate or cost shows on screen or in any export, and the only settings they can change
for a run are the labeling and cutting method.

### S5 — Exports
Given any saved result, when exported, then CSV, XLSX and PDF are for people, and the JSON hand-off file carries
minutes, quantities and the result's capacity answer (D40), never a rate or cost, whoever exports it.

### S6 — Errors
A missing required input stops the run and names it; it is never read as 0. A wire list with no usable rows stops the
run. Unknown terminal codes and gauges, rows with no route length, blank groups, no elevation source and automatic
cutting on the formboard method are warnings listed by row.

### S7 — The simple first screen (【M】 Dec 23)
Given anyone opening the app, Reader included, then it opens on "This week", which asks "Can my crew build N units
this week?". Given a Creator, PowerUser or Admin, when they enter the job's wire list, the units this week and the
people in each shop area, then the answer is the planner's for the same order: the units a week at the limiting area,
then yes with the units to spare or no with the units short. The full planner is the next tab, and "Open the full
planner" opens it with the order filled in. The sample opens with its week typed in (1 unit, 3 people in each shop
area) and its own method, point-to-point, so a fresh install opens on its answer (D32). A Reader sees a note and a way
to saved results instead of the inputs.

## Expectations

- Every labor line is driver count × minutes per occurrence × (1 + allowance), applied once per line; a percent line
  takes its base before allowance.
- Areas: Engineering, Formboard area and Panel area, mapped per line by a configurator.
- Capacity per area: hours per unit = minutes ÷ 60 ÷ target efficiency (shop areas; Engineering has none); units per
  week = headcount × hours per headcount week ÷ hours per unit; headcount needed = demand × hours per unit ÷ hours per
  headcount week, shown to one decimal and rounded up. The lowest units per week among staffed areas is the limit.
- 【M】 Hours per headcount week default to Mexico's legal maximum for the plan year (48 h in 2026, 46 in 2027, 44 in
  2028, 42 in 2029, 40 in 2030), configurable per area.
- Ramp-up: a period is a week; four curves from target T over N weeks (linear, slow, quick capped at T, none); shop
  hours in week n = standard hours ÷ that week's efficiency.
- Crew (【M】 Dec 20 plan): the method tables' minutes are set for a crew still learning. A run's crew is learning (the
  table minutes, the default) or experienced: the steps named in "Steps with a learning cushion" take (table minutes) ×
  (experienced crew pace ÷ 100). Other per-count lines keep their minutes; percent lines (inspection, weighing) follow
  their base; allowance, target efficiency and ramp-up apply once each, as for any crew.
- Engineering once per job (【M】 Dec 20 plan): every engineering line is the job's minutes ÷ the units in this job
  (default 1), marked once per job; the job's whole engineering minutes show in the math and the hand-off file.
- Wire in feet, with a metric switch for input and display (× 0.3048).
- The legacy switch reproduces the owner's workbook rules for the private check; corrected mode lists each difference
  against the rule that caused it.
- No rounding inside a chain of calculations; only for display.

## Goals

Minutes instead of a day per wire list, every number traceable to its driver and source, and the same answer every
time for the same inputs and settings version.

## Approaches considered

1. **Local web app on the template and web starter (chosen).** FastAPI, one SQLite file, Vue page. Right when the
   user wants saved results, roles and exports on one machine with nothing hosted.
2. **A spreadsheet with formulas.** Right for one-off estimates by one person; it cannot hide rates from everyday
   users or keep settings versions.
3. **A command-line tool.** Right for batch runs inside another pipeline; it has no two-tier view.

## Acceptance criteria

| ID | Criterion (observable) | Verified by |
|---|---|---|
| AC1 | A run stops and names the missing method per product type | `test_a_run_stops_until_the_method_is_set`; e2e `calculator.spec.ts` |
| AC2 | A setting change makes a new version with who and when; results record the version | `test_a_configurator_saves_a_new_settings_version` |
| AC3 | The example list gives its known answer through the API and the page | `test_engine.py`, `test_api.py`, e2e `calculator.spec.ts` |
| AC4 | Creator and Reader see no rate or cost, on screen or in any export, and change only labeling and cutting | `test_api.py` team-mode tests |
| AC5 | The hand-off file carries no rate or cost for any role; from D40 (Dec 31) it is format version 2 and its `capacity` block holds the saved result's own capacity figures (units a week per area, the limiting area and its people, the target efficiency, the hours per person-week, the job's engineering minutes), figure for figure | `test_api.py::test_configurators_see_costs_but_the_hand_off_file_never_does`, `test_report.py::test_the_example_hand_off_file_has_the_exporters_shape_and_no_rate_or_cost`; e2e export check |
| AC6 | Saved results are add-only; a rerun makes a new one | `test_api.py` |
| AC7 | Warnings name their row; blank template rows are listed as ignored | `test_engine.py`, `test_api.py` |
| AC8 | A list in meters gives the same answer as the same list in feet; the metric switch shows wire in meters | `test_engine.py` (meters read as feet × 0.3048), `test_metric_switch_shows_wire_in_meters`; e2e |
| AC9 | The last inputs come back on the next visit | e2e `calculator.spec.ts` |
| AC10 | The minutes per panel on screen and in every export come from one calculation, the saved result; the hand-off file's work minutes add up to it | `test_configurators_see_costs_but_the_hand_off_file_never_does` |
| AC11 | Every worked example in the User Guide is what the code gives, in both languages, the PowerUser part included | `test_user_guide.py` |
| AC12 | The private check passes all four of the owner's cases | `backend/scripts/private_check.py`, run outside the repo |
| AC13 | Every formula in the math view, worked from its named values, lands on the engine's figure at full precision; every group sits in brackets | `test_mathview.py` |
| AC14 | Only the wire list is required; every blank input takes "Defaults for a run" and the result, the page and the reports name it | `test_api.py`, `test_report.py`; e2e `calculator.spec.ts` |
| AC15 | The PDF opens on a cover of one line per answer linked to sections that stand alone, then the full tables; the XLSX math is live formulas on named cells, and a spreadsheet program lands on the page's numbers | `test_report.py` (LibreOffice recalculation) |
| AC16 | The page opens on the sample; its note changes to the configurable-system line after any change | e2e `calculator.spec.ts`; `sample.test.ts` |
| AC17 | Save reads "Saved" and stays off until something changes; at 390 px wide nothing scrolls sideways; "See the math" lands below the sticky bar | e2e `calculator.spec.ts` |
| AC18 | The math and the five full tables start folded on the Calculate and saved-result screens, each behind its own button that opens and closes by mouse or keyboard, reports its state (`aria-expanded`) and names its section; the defaults taken, every warning and what the run changed stay in view; See the math opens the math; no number and no export changes (【M】 Dec 21). 【C】 On the Calculate screen a fold stays as set while the inputs change, and each saved result opens folded | `frontend/tests/unit/folds.test.ts`, e2e `calculator.spec.ts` |
| AC19 | An experienced crew works only the steps with a learning cushion at the pace setting, and a pace of 100 % is the learning crew; engineering is the job's minutes ÷ the units in the job, marked once per job on screen and in every export, and the math lands on the engine's figures for both | `test_engine.py` (crew and job tests), `test_mathview.py::test_the_crew_and_the_units_in_a_job_land_too`, `test_report.py` (LibreOffice recalculation with an experienced crew and 3 units), `test_api.py::test_a_run_takes_the_crew_and_the_units_in_the_job`, `test_user_guide.py` |
| AC20 | 【M】 (Dec 22) The app shows its own mark, a multi-pin connector with three wires gathered by a tie on a gold tile (`frontend/public/logo.svg`, with PNG copies for browsers and home screens that take no SVG icon): beside the app's name in the app bar, above the sign-in fields and as the browser tab's icon, served by the backend; no number and no export changes | e2e `shell.spec.ts` |
| AC21 | 【M】 (Dec 22) A run takes an optional panel or product (up to 120 characters) and description (up to 240), one line each, never calculated with; the answer, the PDF's cover, the CSV and the XLSX summary name them (or say the run names none), and a named one follows the result's name on each PDF section's footer, cut to its half of the footer, and atop each XLSX section sheet; a second line or too many characters stop the run with the field's name (the page sends a pasted tab or line break as a space); the sample carries a made-up product; no number and no hand-off field changes | `test_api.py::test_a_run_names_the_panel_or_product_it_is_for`, `test_report.py` (product tests), `frontend/tests/unit/run-inputs.test.ts`, e2e `calculator.spec.ts` |
| AC22 | 【M】 (Dec 23) The app opens on the simple first screen, "This week", for every role. One question as its heading ("Can my crew build N units this week?", or "this week's units" until a demand is typed); three inputs: the job's wire list (pasted or a file, the sample first, with its note and "Start my own wire list" / "Bring the sample back"; 【M】 (Dec 23, 2026) the sample comes with its week typed in, 1 unit and 3 people in each shop area, and its note says that week is made up too; the planner's own sample stays as it is), the units this week, and the people in each shop area, sent as that number in each people field the planner shows except Engineering's, which keeps its setting; everything else left blank, as on the planner. The request body equals the planner's for the same order and goes to the planner's live-answer route, so the simple answer equals the planner's for the same order. One answer: the units a week at the limiting area, then yes with the units to spare or no with the units short, worded as help and naming its condition (the people, Engineering at its setting, the target efficiency), with each area's units a week and hours. "See how it's figured" starts closed and lists what the run used and the planner's capacity steps with the numbers in; "Open the full planner" opens Calculate with the order filled in. It holds no pick of product type, method, labeling, cutting, plan year or crew (its one select is the wire list's length unit); each is a default named under "See how it's figured": on a fresh install an order of the person's own shows the planner's method stop with the server's words, and sends a PowerUser or Admin to the full planner, where the pick is, and once the pick is made both screens answer alike for the same order; a Reader sees a reader note and a way to saved results. English and Spanish; at 360 px nothing scrolls sideways, every tap target is at least 44 px and no text is under 14 px; no figure changes | `frontend/tests/unit/simple.test.ts` (240 generated orders: the simple screen's body equals the planner's; the fill keeps it; the sample's week; the stop with no pick; the Reader; Engineering known by its area at a 100 % target; the planner putting the people in once a pick gives the areas, and its undo note), `backend/tests/test_simple_screen.py` (the same headline as the planner for the sample, the sample with its week and four other orders on both methods; the sample's week answer; the guide example in both languages; the fresh-install stop of an order of the person's own), e2e `simple.spec.ts` (the sample's answer equals the planner's after "Open the full planner") and `simple-fresh-install.spec.ts` (on a fresh install, after the pick on the planner, both screens show the same figure) |
| AC23 | 【M】 (Dec 23, 2026: "Sample carries method", "Point-to-point") The sample carries its own method, point-to-point, for its run only and only while it is untouched, on both screens and even where the site set another method: a fresh install opens "This week" on the sample's answer, not the method stop, and "Open the full planner" shows the same figure; the sample carries its own crew too, experienced (D41, Jan 1, 2027: "Sample experienced"), so the sample's week answers yes, 0.78 units a week to spare at the Panel area in the 2026 plan year (1.71 units a week, 80.91 h a unit, in 2027; on the learning crew it was 0.25 short, 191.61 h), and the planner's crew select reads "The sample's own (Experienced)". The page sends `sample: true` only while nothing changed; the server applies the method only after checking the run is still the sample (its shipped list in feet, every other field blank or the simple screen's week, no one-run change) and refuses a flag on any other run. The result records it as a one-run change of the sample's (`scope` "sample", for the sample's product type only): "See how it's figured" names the method as the sample's own, and the planner's and the reports' list of settings that differ marks that one entry "the sample's own, this run only" ("propio de la muestra, solo esta corrida"). Any change makes the order the person's own, which takes the configurator's method or meets the method stop. No figure of an order of the person's own on the learning crew changes; an experienced order on point-to-point paces the wiring step too, on every product type (D41) | `backend/tests/test_simple_screen.py` (fresh install: the sample answers on point-to-point with an experienced crew, 0.78 to spare, the planner's own sample too, the site's run default still learning; a site on formboard: the sample still on point-to-point and says so, the same order without the flag on formboard; an edited sample stops, a flag on any changed run is refused; a saved sample run keeps its flag and the reports mark only its entry; the method, week and list equal the page's), `frontend/tests/unit/simple.test.ts` (the sample's body and areas on a fresh install and on formboard, dropped on any change; the screen naming the sample's own method and opening the planner on the sample; the planner taking it as the sample, then as the person's own after an edit), e2e `simple-fresh-install.spec.ts`, `simple.spec.ts`, `calculator.spec.ts` |
| AC24 | 【M】 (Dec 23, "Yes, send the fixes", on his final sweep) At 360 × 800, in English and Spanish, the full planner (with an answer saved and its detail open), a saved result, Settings (every setting, and one open for editing), Accounts, the Guide and This week, under the shared app bar and tab row: nothing passes the screen's edge (a table scrolls in its own box), every tap target is at least 44 px tall (44 px wide when it shows only an icon), no text is under 14 px, no word breaks a letter per line, every number box shows its whole value or hint, every select shows its whole chosen option (Dec 24), and the app's title is not cut. On the Spanish page and in the Spanish reports the shipped catalog's part and item names and units read in Spanish (part codes, gauges and wire ranges as they are), the reports' list of settings that differ included, in the page's words (Dec 24); a name or unit that is not word for word a shipped one stays as typed, in both languages; the hand-off file stays English. No figure changes | e2e `phone.spec.ts`; `test_words.py` (`test_shipped_catalog_names_read_in_spanish_and_a_typed_name_stays_as_typed`, `test_every_shipped_catalog_name_and_unit_has_its_spanish`, `test_a_renamed_shipped_material_reads_in_the_language_in_the_exports_changed_settings`, `test_the_reports_print_a_changed_value_as_the_page_prints_it`); `setting-value-words.test.ts` (writes and compares `tests/fixtures/setting-value-words-es.json`); `native-select.test.ts` |
| AC25 | 【M】 (Dec 24, "Fix all three", on his last recheck on his Mac: the exports say exactly what the screen says) Where the CSV, XLSX and PDF show what the page's result shows, they print it in the page's words, in English and Spanish: the capacity answer as the answer card gives it (its label, "units a week" / "unidades por semana", one or many as the page picks, and "Limited by {area}: {n} people needed there for {n} units a week.") and each area as its tile gives it ("29.81 units a week · 1.5432 h per unit · 0.2 people needed"); the list of defaults (its heading, each label and value: "1 person assigned", "Demand, units a week"); the full tables' titles, columns and cells ("Capacity by area", "Counted by", "Jobs per unit", a missing number as "—", a number with the page's decimals, the ignored rows); the methods, the ramp-up curve and the rules ("Hand-written file", "slow start", "legacy rules"); the legacy rules' items; and the list of settings that differ, path and values (a key as plain words in English, a value not set as "not set" / "sin fijar", true and false as the page shows them). A product type reads by its name in the settings in use, so a type renamed after the run reads the same on the screen and in its reports. In a metric export a wire's price is per meter and the route length is in meters, as on the metric screen (the named cell stays in feet; US exports keep the foot). Where a report differs in form only, it says so in its own words: a column whose cells the page shows with a unit ("10 %", "17.00 %") shows the unit beside each number, as the page does, under the page's own title ("Waste", "Efficiency"; in the workbook the cell stays a number, the unit in its format), and the counts table names the route length's unit in its row ("Route length, all wire (m)"), so that cell stays a number; the CSV keeps its numbers at full precision; the workbook keeps them as numbers, each number cell in every sheet (tables, conditions, inputs, math, defaults) formatted with the page's thousands separator and the decimals the page shows it with ("1,250", "2.5"; the plan year reads 2027, as typed), each figure inside a sentence goes through FIXED with those decimals ("1,250 units a week"), and its Inputs sheet holds the values as typed. The questions, captions and cover lines are the reports' own sentences, in the page's terms. The hand-off file is unchanged. No figure changes | `test_screen_words.py` (`test_a_method_not_set_and_a_renamed_product_type_read_in_the_exports_as_on_the_screen`, `test_every_value_and_label_the_screen_shows_reads_the_same_in_the_exports`, `test_the_reports_words_are_the_pages`, `test_the_capacity_answer_reads_in_the_exports_as_on_the_answer_card`, `test_the_workbooks_trimmed_numbers_show_the_pages_decimals_and_thousands`, `test_a_metric_export_prints_the_wire_price_and_the_route_length_in_meters_as_the_metric_screen_does`); `test_words.py` (`test_the_reports_print_a_changed_value_as_the_page_prints_it`, English and the path's keys too); `test_report.py` (`test_the_limiting_area_sentence_follows_the_inputs`, the live sentence after a LibreOffice recalculation; `test_every_number_in_the_workbook_shows_the_pages_thousands_separator`, `test_the_workbooks_conditions_read_the_thousands_as_the_page_does`, `test_the_percent_columns_read_as_the_page_shows_them`); `setting-value-words.test.ts` (writes `pairs_en` and `keys` into `tests/fixtures/setting-value-words-es.json`) |
| AC26 | 【M】 (Dec 23, the public demo, D37) With `CALCULATOR_DEMO=1`: two browsers see only their own saved results, exports and last inputs (another's result answers 404, a new one opens on the sample); the mode switch, sign-in and the account routes and a settings save answer 403 in the page's language, and the page shows no Accounts tab and a read-only Settings with the one-run line; the demo's host names answer and an unknown one is refused; `/api/me` says `demo` and PowerUser; the demo line shows above every screen in English and Spanish only on the demo; the reports (CSV, XLSX, PDF) say "Run on the public demo" ("calculado en la demostración pública") and the visitor id shows neither on screen nor in any of the four exports; a one-run change gives the same result and math as with the demo off, and the method pick is a one-run change. On screen in demo: the line "Public demo: nothing is kept. Run and export as many times as you like." ("Demostración pública: no se guarda nada. Calcule y exporte cuantas veces quiera.") and under it the short second line "What you type goes to this demo's server; other visitors don't see it." ("Lo que escriba se envía al servidor de esta demostración; otros visitantes no lo ven."), both only on the demo; no **Accounts** (**Cuentas**) tab; the who-you-are label "Visitor, Power user" ("Visitante, Usuario avanzado"); **Saved results**' By column "Run on the public demo"; Settings' line "On the public demo the settings are not saved: change a value for your own run only, under Changes for this run only on Calculate." and no **Edit**; at the method stop "Pick the method for {product}. On the public demo your pick is a change for this run only." and, on This week, "Pick it on the full planner, which opens with this job; on the public demo your pick is a change for this run only." (each in Spanish too). The demo's limits (2026-12-25): it keeps each visitor's newest 50 saved results and the newest 5,000 in all (older ones and the last inputs of a visitor left with none are deleted), and leaves a wire list over 200 KB out of the last inputs; a request over 2 MB answers 413; from one address (the last X-Forwarded-For entry), more than 300 live previews a minute, or apart from them more than 60 saved runs or exports a minute, answer 429; a wire list with more than 500 different gauges or 500 different terminal codes answers 422, and so does a one-run change of Ramp weeks outside 1 to 52; a result stores its first 200 row warnings and a line counting the rest; two wire lists or PDF/XLSX exports run at a time and the rest wait, holding no database connection while they wait; every response carries `Strict-Transport-Security: max-age=31536000` and the visitor cookie is always Secure; each refusal reads in English and Spanish. With the switch off every other criterion holds unchanged | `backend/tests/test_public_demo.py`, `backend/tests/test_demo_limits.py`, `backend/tests/test_input_limits.py` (the demo's bounds and warning cap, and locally neither), `frontend/tests/unit/public-demo.test.ts`, `frontend/tests/e2e/public-demo.spec.ts` |
| AC27 | 【M】 (Dec 25, 2026: the owner's answers on the grid evaluation: the grid stays on phones, scrolling sideways with From device pinned on the left; the harness gets the full grid, for typing the list in and for checking it; "Start the harness grid") On Calculate and on This week the wire list is an editable grid, in English and Spanish. The server reads the list for the grid exactly as a run reads it (`POST /api/wire-list`, which calculates and saves nothing; on the public demo it shares the live preview's budget and takes a heavy-job slot) and the grid shows every row, From device, To device, Gauge, Qty and Route inside first, the other nine under More columns, the row number and From device pinned at the left while it scrolls sideways in its own box, at 360 px too. A whole list pasted (its first line a header) or chosen as a file goes to the run as it was; a cell typed, a block of cells pasted from the cell in focus, a row added or removed makes the grid write the whole table back as tab-separated text, which the run reads as the same rows with only the changed cells changed (a column typed into that the list lacked is added under its header), and makes the list the person's own (D38's sample words go). A cell to check shows red and is listed under the grid by row, column and reason: a number cell the run can't read (not a number, since D42 a comma that could be thousands or a decimal mark, or a route below zero), and the cell that leaves a row out of the count (no gauge, no device at either end, a Qty of 0 or less); a list missing a required column marks no row. AG Grid Community's own clipboard is an Enterprise module, so the grid reads a paste itself. 【M】 (Dec 25, 2026, "Yes, 44 px") On a phone (under 600 px wide) every grid's rows are 44 px tall, each cell a tap target (AC24); elsewhere they keep the approved 32 px. No figure changes: the sample, the guide's example and the private check give every figure they gave | `backend/tests/test_wire_grid.py` (the server's reading equals the fixture's tables; the page's texts read back as the same rows; the sample's whole result unchanged after the grid writes it back, and after a cell is cleared and typed back; the marks; an XLSX file read as the run reads it; the route, its 422s and the Reader's 403 in `test_api.py`), `backend/tests/test_demo_limits.py::test_the_wire_list_grids_reading_shares_the_previews_budget`, `frontend/tests/unit/wire-grid.test.ts` (writes the fixture's tables as the server's test reads them; edits, blocks, whole-list pastes), `frontend/tests/fixtures/wire-grid.json`, e2e `wire-grid.spec.ts` (a pasted list sent as pasted, a cleared and retyped cell giving the same result, a cell that is not a number, a block paste giving its CSV's result, the sample made the person's own by a cell, rows and columns, 360 px in Spanish with 44 px rows, 32 px rows on a wide screen, This week), `calculator.spec.ts`, `simple.spec.ts`, `phone.spec.ts` |

## Known-answer checks

All on the made-up `examples/example-wire-list.csv`, Standard panel on formboard, demand 4 per week, plan year 2027,
one person per area, 2 estimated elevations, customer file labeling, manual cutting, the seed settings. Source: hand
calculation from the counting rules and time standards above (the owner's spec, 2026-12-16), shown beside each
assertion in `backend/tests/test_engine.py`.

| Input | Expected | Tolerance | Source |
|---|---|---|---|
| Minutes per panel | 224.994441 | ± 0.000001 min | hand calculation, `test_engine.py` |
| Formboard area minutes | 78.70485 | ± 0.00001 min | hand calculation |
| Formboard area, units per week | 46 ÷ (78.70485 ÷ 60 ÷ 0.85) | exact | hand calculation |
| Limiting area | Formboard area | exact | hand calculation |
| Wire, 14 AWG, per panel | 9.35 ft | exact | (2 × 4 + 0.5) × 1.10 |
| Hours per headcount week, plan years 2025 to 2031 | 48, 48, 46, 44, 42, 40, 40 | exact | the 2026 labor reform (README) |
| Quick ramp, week 4 of 5, target 85 % | 85 % (capped; the legacy switch gives 89.76 %) | exact | the spec's correction rule |
| A product type with no method set, on an order of the person's own | no rule applies: the run stops | exact | S1 |

The owner's four private cases (two panel calculators, an older reference panel and a time study) are checked to
± 0.01 h and ± $0.01 by the private check; their figures are not published.

## Where data goes

Run as the README's Run section starts it, nothing leaves the machine, as far as the backend's code paths and
dependencies show: the backend serves the page and the API on 127.0.0.1 and writes one SQLite file under
`backend/data/`; the page calls only that API. Exports are files the user downloads. The public demo
(`CALCULATOR_DEMO=1`, D37) is started instead on every address (0.0.0.0) behind the host's HTTPS proxy (README ›
Public demo): what a visitor types goes to the demo's server and is not shown to other visitors, and on a host whose
disk does not persist it is kept only until that disk is lost (Render's free web services lose it on sleep, restart
and redeploy).

## Out of scope

Devices, ducts, DIN rail and enclosure cost; machine-crimp and ferrule-only times; a split of kitting from cutting on
the formboard method; live links to other apps (version 1 links are files); one panel design per run.

## Stack and deployment

Follows Calculator conventions note v1.4 (`docs/CONVENTIONS.md`); the settled decisions are in `docs/SETTLED.md`.
Delivery rung: 1 user space, no admin.
Licence: MIT (D8).
Interface language: English and Spanish, switchable on screen. Since Dec 22 the backend writes the messages the app
itself raises, the field checks and the result's texts, and the page and reports show settings, in the page's
language (`backend/app/words.py`); the hand-off file stays English.
Platforms: Linux (tried); macOS (the owner's machine, not tried here).
Web interface: follows the visual standard, from the web starter.
Ports: 8714 for the backend, 5714 for the page (the conventions note's fourth pair).

## Decisions made while building

Each restates a spec rule in code terms, or settles a gap the spec left; none changes a spec known answer.

- D1 Job engineering on the point-to-point method counts once per job (since D23; before Dec 22, once per unit, which
  is the same with one unit in the job).
- D2 A blank Qty is 1, as the wire list rule says.
- D3 Mounting devices counts distinct From and To devices other than JUMPER and GND.
- D4 The legacy switch reproduces the workbooks' wire basis for material; their other material rules are the
  corrections listed, so legacy material differs from corrected material only in wire.
- D5 The length unit of the wire list is a run choice (feet or meters), so a list in meters is read correctly.
- D6 The limit is the lowest units per week among areas with headcount entered; with no headcount, no limit is named.
- D7 With the legacy switch on, blank template rows count as the workbooks counted them; in corrected mode they are
  ignored, and a run of them is listed as one range.
- D9 Security limits, set after the security audit before the first push: the server answers only to `127.0.0.1`
  and `localhost` (the public demo, D37, also answers its own host names); a sign-in lasts 12 hours; five failed sign-ins for one username in 15 minutes make it wait;
  request bodies over 12 MB (a chunked body counted as it arrives), wire lists over 20,000 filled lines or with a
  filled line past their 100,000th line (blank ones counted while the list is read; past it, the first blank line ends
  the list, so a sheet's formatted empty rows far below a list read as before) and XLSX files that expand past 50 MB are
  refused; a count or length that reads as "nan" or "inf", a list the CSV reader can't read and a setting holding a
  number that is not finite answer 422 (added on 2026-12-25 after the security audit, "Audit first"). The Ramp weeks
  bounds (1 to 52, the seed file's) and the cap on stored row warnings apply on the public demo only (AC26); locally a
  value past them is the person's choice and a result keeps every warning.
- D10 Change notes (on a settings version or on one setting) reach PowerUser and Admin only, since a note may name a
  rate; Creator and Reader see each setting's shipped note.
- D11 History lists the latest 500 saved results; older ones stay saved and open by their id.
- D12 The ramp-up table and chart show the limiting area's units per week; the CSV and XLSX exports carry every
  area.
- D14 Settings shipped as estimates are named in one warning on every result that uses them, so the hand-off file
  carries it too; a value a configurator enters is no longer an estimate.
- D15 A setting of the right kind that the rules can't use (a zero divisor, a missing entry) stops the run with a
  plain message instead of an error page.

- D16 (Dec 19 rebuild) When a run stops because its product type has no method, a PowerUser or Admin picks the method
  on the Calculate screen; the pick saves a settings version with a note. There is still no default method (S1).
- D17 (Dec 19 rebuild) Only the wire list is required. A new setting, "Defaults for a run", fills blank fields: one
  unit a week, one person per area, the first product type and the first labeling and cutting methods; the plan year
  is the current year. The result lists every value that came from there.
- D18 (Dec 19 rebuild) The report sections are capacity, labor per unit, material per unit, and cost per unit (labor
  plus material) for PowerUser and Admin. The answer is units a week at the limiting area. (Order since Dec 22: D26.)
- D19 (Dec 19 rebuild) A table setting that differs from its default is listed in the reports one changed entry per
  row, by its path, instead of the whole table twice.
- D20 (Dec 19 rebuild) Shown numbers round the way a spreadsheet does (the value read to 15 significant digits, halves
  away from zero), so the page, the math, the PDF and a recalculated XLSX agree to the last digit shown.

- D21 (Dec 19 hands-on test) In the XLSX the limiting area and its people needed are formulas, so a change on the
  Inputs sheet that moves the limit moves the sentences with it. The ramp-up stays the one for the area that limited
  the run as saved, and its caption says so.
- D22 (Dec 19 hands-on test) A numbers line writes each value with as many more decimals as a hand check needs (at
  most six more) to land on the result it writes.

- D23 (Dec 22, the owner's Dec 20 plan) Engineering is done once per job: a new run input, "Units in this job" (whole
  units, 1 or more, default 1 in "Defaults for a run"), divides every engineering line. One unit gives the figures
  from before, so the known answers and the private check do not move.
- D24 (Dec 22, the owner's Dec 20 plan) The crew is a run choice everyday users pick, like the labeling and cutting
  methods: learning (default, the table minutes) or experienced. Two settings, PowerUser and Admin only: "Experienced
  crew pace" (33 % of the table minutes, an estimate: the table minutes run about 3 times a published study's, so a
  third) and "Steps with a learning cushion"
  (formboard: kit and cut, trim excess, fit and crimp, lacing, buzz test; point-to-point: trim, fit and crimp, buzz
  test). Engineering, mounting and the point-to-point wiring step are left out until a published or measured figure
  checks them; since D41 (Jan 1, 2027) the wiring step is in, on point-to-point. The note's list of everyday run
  choices names labeling and cutting; the crew is one more, for the note's next version.
- D25 (Dec 22) A long formula in the PDF's math that reaches the foot of a page goes on at the next page's top
  instead of breaking inside a word.

- D26 (Dec 22, the calculator's own face, the owner's Dec 20 plan) The page's per-unit facts and the reports run in the
  order a harness area plans: does the week hold the demand (capacity, with the people needed and the ramp-up), then
  the wire, terminals and tie wraps to kit, then the minutes per unit (engineering marked once per job), then the cost
  for PowerUser and Admin. 【C】 The alternative was the Dec 19 order (minutes before material); kitting and cutting
  wire is the first floor step and the purchase list, so material comes first. Cost per unit's labor and material
  parts are shown so they add up to the cost as shown, as the cutting room's crew hours are; no figure changes.

- D27 (Dec 22, the owner's check on his own database, his "Fix all") The full tables (page, PDF, XLSX, CSV) follow
  D26: areas, ramp-up, material, labor lines, then the wire list's counts. 【C】 The ramp-up sits with capacity, as D26
  puts it; the counts come last because both material and labor come from them. The math's cost ends with a step that
  shows labor and material as the answer shows them: each rounded to two decimals, and the part that takes the
  missing hundredth worked as the cost as shown less the other part. A shipped note a later version reworded reads in
  today's wording (`RETIRED_WORDS`, api.py), and the words inside a setting's value read in Spanish on the Spanish
  page (`frontend/src/lib/settingValueWords.ts`). No figure changes.

- D28 (Dec 23, the owner's sweep of all four calculators, his "address all findings") A result the previous version
  saved on a store from before the crew and the units in a job lists no change nobody made: on read, an entry a later
  version added inside a setting's value (`GROWN_VALUES`) takes the value its run took while it was missing (resolve's
  fallback) where the saved list lacks it, and a setting left equal to its default is dropped (`grown_filled`,
  api.py); the saved row is never changed. The saved list reads the sample's name in the page's language too. Words the
  app writes read in the page's language: the field and step names in a changed entry's path, the blank run name
  (stored as "" since Dec 23; "Untitled run" before), the sample's name, product and description, the solo user and
  the seed file as who saved a version, the method pick's note (saved in English since Dec 23, read in either
  language), the field named in a refused value, and the export's file name ("resultado-" on the Spanish page; the
  hand-off JSON keeps its English name and contents). 【C】 The download header's plain file name is ASCII, its
  accents dropped ("Línea" as "Linea"), since a name in another script failed the download; the name with its own
  letters goes in `filename*`, so the hand-off JSON keeps the file name earlier versions gave it. No figure changes.

- D29 (Dec 23, the owner's recheck on his Mac and his feedback on the footer) The page's footer and each PDF page's
  footer read "Made by Manuel Campos for the manufacturing industry" ("Hecho por Manuel Campos para la industria
  manufacturera"), the PDF's with its page number; the font and icon licences are named in the README's *Credits*
  and in their licence files, not on the page. On the page, a percent work line names what it is counted by as the
  reports print it, "% of Assembly" ("% de Ensamble"), in both languages. A setting's edit box shows a shipped note in
  the page's language; saved unchanged, the note stays as shipped (English), so the Spanish page does not turn it
  into a note of its own. No figure changes.

- D30 (Dec 23, the simple first screen, approved by the owner on 2026-12-23: "Looks perfect!!!" on the cutting room's
  mock, "Yes, go with these." on the opening questions, "Yes, for every role", and "Wire list" for this calculator's
  first input) The app opens on "This week" ("Esta semana"); the planner keeps its tab, "Calculate". The screen holds
  no math of its own: `frontend/src/lib/simple.ts` turns its three inputs into the planner's fields and sends the
  planner's body (`lib/run.ts` toInputs) to `/api/preview`; every number shown is read from that answer, and the
  units to spare or short are (units a week at the limit) − (demand), each as shown to two decimals. Yes or no is the
  planner's own test (demand above the capacity turns its card to a warning). 【C】 The people go to each area the
  product type's method gives a line other than engineering; Engineering, like the plan year (the current year), the
  product type and the run choices, takes what a blank planner field takes, and "See how it's figured" names each. The
  sample's week is in D31. The wire list's unit is the planner's select. The inputs last while the app is open,
  across tabs, not across a reload, which brings the sample back. A Reader sees no planner
  and the planner shows a Reader no note, so the reader note is new words: what the account does, and a button to
  saved results. At exactly 360 px wide the units switch showed both in the app bar and in the tab row, and the
  Spanish app bar passed the screen's edge by 6 px; the app bar's switch now steps aside below 361 px, where the tab
  row's takes over.

- D31 (Dec 23, 2026, the owner's "Yes" to "the sample comes with a week's demand and crew filled in, so it reads like
  a real week", under his standing rule that the calculators stay open and generic, with no pick of product type, method,
  labeling, cutting, plan year or crew on the quick screen (its one select is the wire list's length unit), only what
  a line leader reads from the order or already knows) On "This week" the sample comes
  with 1 unit this week and 3 people in each shop area (`lib/simple.ts` SAMPLE_WEEK); Engineering keeps its setting.
  They are typed values, so the planner's own sample (demand and people blank) and every figure stay as they were.
  "Open the full planner" carries them over; since D32 the sample stays the sample there, with its own method and its
  note, and any other order is the person's own, with the own-order note. The sample
  note adds that its week is made up too; a change to the week, like a change to the list, makes the order the
  person's own. With the shipped settings in the 2026 plan year the sample's week answers yes, 0.48 units a week to
  spare at the Formboard area on formboard (now an order of the person's own, as after any edit), and no, 0.25 short at
  the Panel area on point-to-point, the sample's own method since D32 (since D41, with the sample's own experienced
  crew: yes, 0.78 to spare). Until a number is typed, a
  Reader's question stays "this week's units". The method stop holds no pick: it shows the server's words and sends a
  PowerUser or Admin to the full planner, where the pick is (the settings note a pick saves is the planner's). Until
  then the method gives no shop area, so the body carries no people; "Open the full planner" carries the people as
  typed beside it, and the planner puts that number in each people field but Engineering's once the pick gives the
  method's areas, as a person typing it there would, so both screens answer alike. A fill that replaces the planner's
  own inputs shows the undo note, as loading the sample does. Engineering is known by the area the method gives its
  engineering lines only, never by an efficiency of 1, which a 100 % target gives every area.

- D32 (Dec 23, 2026, the owner's answers: "Sample carries method", to whether the sample carries its own method only
  while it is untouched, the way the cutting room's sample carries its own 40 plies, an order of the person's own still
  needing the configurator's method; and "Point-to-point", to which method, as it fits the direct-wiring study the
  sample was checked against. On a fresh install no product type has a method (settled decision 1), so a first visitor,
  the demo included, met "a method isn't set" instead of the sample's answer.) While the sample is untouched it runs on
  point-to-point for its run only, even where the site set another method, as the cutting room's sample plies override
  the site's maximum plies; the owner was told so and did not object. The page sends `sample: true` only while nothing
  changed (`lib/run.ts` toInputs; the key is left out of every other body, so those bodies are as they were) and gives
  the sample that method's people fields (`lib/run.ts` SAMPLE_METHOD, `areasFor`); the server (`app/sample.py`)
  checks the run is still the sample, its shipped list (by digest) in feet with every other field blank or the simple
  screen's week and no one-run change, and refuses the flag on any other run, then sets the method for the run default
  product type and records it in the settings that differ as a one-run change with `scope` "sample" and that product
  type as `sample_key`, so only that entry reads "the sample's own, this run only"; the saved inputs keep the flag, and
  the planner reloading them takes the sample again. Any change makes the order the person's own: the configurator's
  method, or the method stop. On "This week" the sample's week answered no, 0.25 units a week short at the Panel area
  in the 2026 plan year; since D41 it carries its own crew too and answers yes, 0.78 to spare (AC23), and "See how it's
  figured" names the method "(the sample's own)". The guide's example
  sets its own method (formboard) with a typed week, so it is an order of the person's own and its figures stand.

- D33 (Dec 23, 2026, the owner's "Yes, send the fixes" on the findings of his final sweep at 360 px and in Spanish)
  On a phone (the page 700 px wide or less) the tabs, the app bar's buttons, the inputs and selects, the fold
  buttons, the details toggles, the undo note's button and the icon-only button are at least 44 px tall (the icon-only
  one 44 px wide too), the hint lines and the limiting area's flag are 14 px, a setting's value puts each name above
  its value, since a long Spanish name beside its value left the value a letter wide, and the estimated elevations and
  jumpers take a whole row, as the product type does, so "De la lista de cables" shows whole. The desktop layout is unchanged,
  and so is the quick screen's own layout. The shipped catalog's generic example names (wire master, terminal lookup,
  tie-wrap parts, consumables) and units read in Spanish on the Spanish page, in its math and in its reports
  (`mathview.MATERIALS_ES`, held equal to the page's `lib/settingValueWords.ts`): "Wire, 10 AWG" is "Cable, 10 AWG",
  "Tape" is "Cinta", "roll" is "rollo", "pc" is "pz". This replaces "the catalog's parts and items stay as written"
  (settled Dec 22): a name or unit that is not word for word a shipped one stays as typed, in both languages, as a
  rewritten note does; part codes, gauges and wire ranges stay as they are; the hand-off file stays English. No figure
  changes.

- D34 (Dec 24, 2026, the owner's "Fix all five" on Dec 23, on the faults his recheck on his Mac found, two of them here)
  The Spanish reports' list of settings that differ (CSV, XLSX, PDF) prints each entry's value in the words the page's
  list prints (`ResultDetails.vue`, `valueWord` with the entry's last key), capitals included: under a part or item, a
  name word for word a shipped catalog name reads in Spanish and any other stays as typed, even one that matches a
  step or product name; a code, gauge or wire range stays as typed; elsewhere a shipped key or name (a product type, a
  step id or name, an area, a method, a stage, a size), a count, a unit, a style, a kind, a setting a table line takes
  its minutes from, a ramp-up curve or a source reads in the page's Spanish, and any other text as the page prints it
  (a code-style key as plain words, so a typed unit "box" reads "Box"). So a renamed "Tape" lists "Cinta" → the typed
  name, a unit "roll" lists "Rollo", a style "stud" "Perno", a kind "percent" "Porcentaje", a source "table" "Tabla"
  and a step id "crate" "Huacal". The server keeps its own copy of the rule (`exports.page_value_word`); the page's
  unit test writes the page's word for every text in the seed file under its key and for every shipped word the rule
  knows, with typed names, under catalog and other fields, into `frontend/tests/fixtures/setting-value-words-es.json`,
  and `test_words.py` holds the server's rule to that same file, so a change to either side fails a test until both
  agree. The English reports and the hand-off file are unchanged. On a phone (the page 700 px wide or less) the
  product, labeling, cutting and crew selects on the planner take a whole row, and every select there (the one-run
  setting's too) shows its whole chosen option, wrapping when it needs more than a line, where it cut
  "Por defecto (Archivo del cliente)" short; the select lies transparent over that box and on top of it, so a tap
  opens the browser's own list and the keyboard and a screen reader work the select as before; the shared select
  (Accounts) does the same, and both show the focus ring on keyboard focus (`:focus-visible`). No wording changes; the
  desktop layout and the quick screen are unchanged. No figure changes.

- D35 (Dec 24, 2026, the owner's "Fix all three" on Dec 24, on the faults his last recheck on his Mac found, one of
  them here: the exports do not say exactly what the screen says) The reports say what the screen says (AC25). His
  recheck found two cases: a method no one set printed blank in the list of settings that differ where the page
  says "sin fijar", and a product type renamed after the run kept its shipped name in a report's row where the page
  shows the new one. The sweep of every export row against the page's result found the same kind of mismatch in
  English and in Spanish: the English list printed keys as the settings hold them ("standard", "buzz_test", "roll")
  where the page prints plain words ("Standard", "Buzz test", "Roll"); true and false printed "True" and "False";
  the reports named a labeling method, a curve and the rules in words of their own ("Hand file", "slow", "Legacy (the
  old sheets' rules)"); the list of defaults had its own heading, labels and bare numbers; the full tables had their
  own titles and columns ("Labor lines", "Driver", "Minutes per occurrence"), named a job's count "Jobs", printed a
  missing number blank, printed "46.0" and "2.0000" where the page prints "46" and "2", and left out the ignored rows
  the page lists; a legacy item printed a count's key ("driver: sub_bundles"). Each now prints the page's words
  (`exports.PAGE`, held to the locale files, `lib/units.ts` and `lib/names.ts` by `test_the_reports_words_are_the_pages`),
  and the server's copy of the page's list rule now covers English and the path's keys (`exports.value_word`,
  `key_word`), with the page's unit test writing those words into the same fixture file. The export route hands the
  reports the current settings' product type names. The workbook's sheets keep their names; its numbers stay numbers,
  each formatted with the page's thousands separator and the decimals the page shows it with (a number the page shows
  without trailing zeros takes the decimals its text shows: "1,250", "2.5", never General's "1250"), and a default's
  number takes the page's words as its format ("1 person assigned", "1,000 units a week"). The separate review then
  found the capacity's answer and area lines still in the reports' own words ("Unidades a la semana", "for 37 a
  week"): they now take the answer card's and the area tiles' words (`answer.*`, `side.hours`), one or many as the
  page picks, live in the workbook too; and two metric cells that disagreed with the metric screen, the wire price per
  foot beside the unit "m" and the route length in feet, now print the page's per-meter price and its route length in
  meters (JUDGMENT.md). The lead under the list of defaults starts a line in the PDF and the workbook,
  so it takes a capital. The hand-off file is unchanged. No figure changes.

- D36 (Dec 24, 2026, the owner's "Fix all four", on the spots his final recheck on his Mac found, three of them
  here) On a phone (the page 700 px wide or less) the Guide's worked-example boxes wrap at their edge
  (`white-space: pre-wrap`, a long word broken only where a line has no space left), so each reads whole with its
  expected answer at 360 px, where 5 of 8 in English and 7 of 8 in Spanish ran past the box; at 1280 px every line
  already fits, so the desktop is unchanged. The examples' text is unchanged, and `tests/e2e/guide-examples.spec.ts`
  checks every box in both languages at both widths. The workbook gives every number
  cell the page's thousands separator and decimals, where the conditions ("1250 units a week", "1500"), the Inputs
  sheet (1250, 2383.8, 3983) and the math's counts printed General's figures; a condition that is one figure stays a
  number with that format, and a figure inside a sentence goes through FIXED with the decimals its text shows
  (AC25). The CSV's text cells embed no figure the screen shows otherwise, so it is unchanged there. The ramp-up's
  and the material's percent columns take the page's titles ("Efficiency", "Waste"; "Eficiencia", "Desperdicio") and
  put "%" beside each number as the page does, in the CSV, the workbook (the cell a number, `"%"` in its format) and
  the PDF. The workbook's decimals are fixed when the file is made: an hours cell shows the page's decimals in its
  format, and a later edit to an Inputs cell recalculates the figure but keeps that format, a known and accepted
  behaviour. The PDF's material table gives the kind, unit, per week and waste columns the width to hold each word
  whole ("Desperdicio", "Unidad", "Consumable", "2,103,062.50"), from the item column, whose names wrap between words.
  The hand-off file is unchanged. No figure changes.

- D37 (Dec 24, 2026, the owner's decisions of Dec 23 for the four public demos: "It doesn't matter if these do not
  save data. they should be good enough to allow the user to perform calculations on demand and allow the user to
  export its results. A single user should be capable of running multiple analysis at their will."; settings "Own run
  only, otherwise it would be very confusing for each user."; the line "Public demo: nothing is kept. Run and export
  as many times as you like.") One switch, `CALCULATOR_DEMO=1`, off by default, puts the app online as a public demo;
  off, the app is as before. On: it answers the host names in `CALCULATOR_ALLOWED_HOSTS` (comma separated) besides
  127.0.0.1 and localhost; it is solo whatever mode is stored; the mode switch, sign-in, sign-out and the account
  routes answer 403 ("The public demo has no sign-in, accounts or team mode.") and the page has no **Accounts** tab;
  each browser is its own visitor by a random id in an HttpOnly, SameSite=Lax, Secure cookie, a PowerUser,
  and its saved results, their exports and its last inputs are its own (another visitor's result answers 404, a new
  visitor opens on the sample); the id is stored only as a hash and is shown neither on screen nor in an export
  (`test_public_demo.py` checks the saved run, the list, the result, `/api/me` and the CSV, XLSX, PDF and JSON exports). Saving settings answers
  403 ("The public demo keeps its settings as they are: …") and **Settings** says values change for your own run
  only; the one-run changes work as before and stay marked, and the method picked at the method stop is a one-run
  change of the method per product type instead of a saved version. `/api/me` carries `demo`, and a line above every
  screen gives the owner's words (in Spanish "Demostración pública: no se guarda nada. Calcule y exporte cuantas veces
  quiera.", in the page's usted). The reports say "Run on the public demo" ("calculado en la demostración pública")
  where solo says "Run on this computer". No figure changes: a one-run change gives the same result and math as with
  the demo off (`backend/tests/test_public_demo.py`, `frontend/tests/unit/public-demo.test.ts`,
  `frontend/tests/e2e/public-demo.spec.ts`).

- D39 (Dec 25, 2026, AC27) How the grid keeps every figure: the server alone reads the list's rows and cells, with the
  steps a run uses; the page reads a paste only to tell a whole list from a block of cells and to split a block into
  cells. Its reading for the grid (`wirelist.table_of`) and a run's (`rows_from_table`) share the line reading, the
  header match, the row build and the left-out rule (`wirelist.left_out`, which the count now calls), so the grid
  cannot show a row the run reads another way. Past that, the page holds no reading rules: it writes a changed table
  as tab-separated text (header first, a cell with a tab, quote or line break quoted, a blank row as an empty line),
  and a fixture both sides check holds that the server reads that text back as the rows it read before. An unedited
  list, pasted or chosen as a file, reaches the run unchanged; after a cell edit the list goes as typed text with no
  file name. A paste whose first line names two columns or more is a whole list; any other paste is a block of cells.
  The grid marks only what the run itself refuses or leaves out; the run's warnings (an unknown gauge or terminal, no
  route length, no group) stay in the result's warning list. The agent's choices, not the owner's: the empty grid's
  three blank rows, the first eight marks listed with a count of the rest, the row count's words, and the marks'
  wording in both languages.

- D40 (Dec 31, 2026, the owner's "Yes, that is fine." to the calculators sending their capacity answer in the hand-off
  file, and his rule that day: "once the data from the calculators is imported or pulled into the CORE apps, then the
  CORE apps take priority and precedence ... there might be cases where the CORE app may have access to additional
  variables, cases or scenarios not contemplated originally on the Calculators and therefore is possible to have
  different results from the CORE app when compared directly with the calculator. That doesn't make the calculator as
  incorrect or defective, and must be clear on that.") The hand-off file is format version 2 under the conventions
  note v1.4 and gains one block, `capacity`, copied from the saved result with no arithmetic of its own: the units a
  week the limiting area can build, the limiting area with its people assigned and needed, the target efficiency,
  each area's people, hours per person-week, units a week and people needed, and the job's engineering minutes with
  the units in the job. The engineering line that rode in the flags in format 1 moves into the block. No rate or cost
  goes in it (`strip_costs` still runs on the whole file). The page, the CSV, XLSX and PDF and every figure are
  unchanged. The agent's choices, not the owner's: the field names, the people needed beside the people assigned, and
  the per-area hours per person-week, since the hours are set per area.

- D41 (Jan 1, 2027, the owner's "Sample experienced", his pick among three options after the audit of that day found
  the untouched sample opening on 191.61 h for one 500-wire cabinet, about 5 times the published study it is shaped
  like, and its note's check made on the formboard table while the sample runs point-to-point) Two changes, both
  shipped values, no rule changed. (1) "Steps with a learning cushion" adds the point-to-point wiring step, the 74 % of
  point-to-point's minutes a wire that D24 left out until a published figure checked it: the sample's experienced
  minutes for the work a published estimating guide times at 6 a wire (label, cut, wiring, trim, fit and crimp, connect
  and torque) come to 6.6407, 11 % over (`test_engine.py`). A store that still holds the shipped list from before, word
  for word with its shipped source, reads the new one (`api.RETIRED_VALUES`), with the note's new wording
  (`api.RETIRED_WORDS`); a list a PowerUser or Admin saved, the old one included, stays as saved. An experienced order
  of the person's own on point-to-point now paces the wiring step too, on every product type (the guide's check is on
  the standard one). (2) The untouched sample carries its own crew, experienced, as it carries its
  method (D32): the server sets it as the run's default crew for that run only and records it in the settings that
  differ with `scope` "sample" and `sample_key` "crew", so the planner and the reports mark "Defaults for a run ›
  Crew" "the sample's own, this run only"; "See how it's figured" names the crew "(the sample's own)", and the
  planner's crew select reads "The sample's own (Experienced)" while the sample is untouched (`lib/run.ts`
  SAMPLE_CREW, which a test holds equal to `app/sample.py`). An order of the person's own still takes the learning
  crew by default (settled, Dec 22). The sample note says the cabinet is built by an experienced crew. The sample
  on "This week" moves from no, 0.28 short (191.61 h a unit, 4.2 people) to yes, 0.71 to spare (80.91 h, 1.8 people)
  in 2027; the private check, whose cases run the learning crew, is unchanged. The agent's choices, not the owner's:
  the reading of old stores, the select's wording, the Spanish, and recording the crew through the run defaults.

- D42 (Jan 1, 2027, the owner's "Act" on the audit's wire-list finding: a pasted "2,5" was read as 25 ft with no word,
  a route below zero was taken and subtracted wire, and the Spanish page refused a list headed in its own column
  names, naming the missing ones in English) A number cell in the wire list takes the same comma rule as the page's
  own number fields (`lib/run.ts` numberOf): "2,5" reads 2.5, "1,234,567" and "1,250.5" read as thousands, and
  "1,200", which could be either, stops the run naming its row and column and both ways out ("write 1200 for
  thousands or 1.200 for a decimal"). A route inside or outside below
  zero stops the run the same way; a Qty of 0 or less still leaves its row out, as before. The grid marks both cells
  ("ambiguous", "negative"). The headers the list takes add the Spanish page's column names and a few short forms
  (origen, destino, calibre, cantidad, cant, ruta dentro, ruta fuera, grupo, submazo, ramal, nivel and the rest), on
  both sides (`wirelist.COLUMNS`, `lib/wiregrid.ts` HEADERS, the fixture holding them equal), so a list headed in
  Spanish reads figure for figure as the same list headed in English; the messages that name a column name it in
  the page's language. A header that names any required column in English is read by the English names alone, as
  before, so an English list's extra column headed "Nivel" or "Destino" stays unread (`wirelist._index`). What reads
  differently: a number written like "1,200" (a comma and exactly three digits after it), which read as thousands and
  now stops the run, and a route below zero, which now stops it; a list with points or no commas, headed in English,
  reads as before, so the sample, the guide's examples and the private check give every figure they gave. The
  agent's choices, not the owner's: refusing the ambiguous form rather than guessing thousands (the page's fields'
  rule), the English names first, the short forms, the words.

## Open questions

- [x] D38 — When the person's own wire list replaces the sample's on Calculate, the sample's name, product and
  description · options: A) go blank when the wire list is typed, pasted or chosen as a file; words the person typed
  stay (this pull request) B) go blank on any change, as This week does C) stay, as before · recommended: A · waits
  on it: the run-name fix in `frontend/src/lib/run.ts` and `RunScreen.vue`, its tests in
  `frontend/tests/unit/run-inputs.test.ts` and `frontend/tests/e2e/calculator.spec.ts`, and the guide's sentence.
  Answered A (2026-12-25): "Sample fields" (when his own wire list replaces the sample's, the sample's name,
  product and description are cleared; anything he typed stays).
- [x] D8 — The repository's licence · options: A) AGPL-3.0 (a capacity piece that could become a product) B) MIT (a
  small one-off app) · recommended: A · waits on it: the LICENSE file. Answered B (2026-12-17): "Yes, MIT for all
  four". `LICENSE` is MIT, copyright Manuel Campos.
- [x] D13 — The word-for-word copy of the conventions note as `docs/CONVENTIONS.md` · options: A) a copy with the
  owner's name, the private folder's location and the private repository's name taken out B) no copy; this SPEC
  names the version it follows · recommended: A · waits on it: `docs/CONVENTIONS.md`. Answered A, with the owner's
  name kept (2026-12-17): "Reword" (no client or employer named anywhere public) and "Keep my name, I am the author."
  `docs/CONVENTIONS.md` is that public copy: every rule as in v1.1, with where the owner keeps private files left out.

## Approval

Approved on 2026-12-16 by the owner's recorded approval of the spec (revision 22) and the conventions note v1.1.
Changes after approval: D1 to D7, D9 to D12, D14 and D15 above, recorded while building; D16 to D22, recorded in
the Dec 19 rebuild onto the shared foundation, which the owner approved on 2026-12-19; AC18, added on 2026-12-21 at
the owner's request; D23 to D25 and AC19, added on 2026-12-22 from the plan the owner agreed on 2026-12-20 after his
blind test (an experienced-crew setting and engineering once per job). S7, AC22, D30 and D31, added on 2026-12-23: the simple first
screen, which the owner approved that day for all four calculators ("Looks perfect!!!", "Yes, go with these.", "Yes,
for every role") and for this one with the job's wire list as its first input ("Wire list"), with the sample's week
filled in ("Yes", D31). AC23 and D32, added on 2026-12-23 on the owner's answers that day: the sample carries its own
method ("Sample carries method"), point-to-point ("Point-to-point"). D37 and AC26, added on 2026-12-24: the public demo, on the
owner's decisions of 2026-12-23 quoted in D37. The agent's own choices there, not the owner's: the usted form of the
Spanish line (the owner gave the Spanish only as an example), the visitor cookie lasting a browser session, the
who-you-are label "Visitor", the wording of the refusals, of Settings' one-run line and of the method-stop lines, and
"Run on the public demo" in the reports. AC26's second demo line, added on 2026-12-25 on the owner's "Add a short
second line" that day; its wording, in English and in the usted Spanish, is the agent's. AC26's demo limits and D9's
added limits, added on 2026-12-25 on the owner's "Audit first" that day, before the demo goes online: the security
audit's findings fixed; the limits' values and the refusals' wording are the agent's. The separate review's findings
on them, fixed once the same day: the preview's own budget, the line rule, and the demo-only bounds and warning cap.
AC27 and D39, added on 2026-12-25 on the owner's answers that day on the grid evaluation (the grid stays on phones,
scrolling sideways with From device pinned; the full grid, for typing the list in and for checking it) and his "Start
the harness grid"; D39's choices are the agent's, as it says. D40 and AC5's capacity block, added on 2026-12-31 on
the owner's words of that day quoted in D40; its choices are the agent's, as it says. D41, and AC23's crew, added on
2027-01-01 on the owner's "Sample experienced" that day, his pick among three options after the Jan 1 audit; its
choices are the agent's, as it says.
D42, and AC27's new marks, added on 2027-01-01 on the owner's "Act" that day on the audit's wire-list finding; its
choices are the agent's, as it says.
