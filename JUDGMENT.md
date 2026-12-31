# Judgment log

What reviews changed, newest first. The rules for this file are in `CLAUDE.md` › *Judgment log*.

- **2026-12-25 — The wire-list grid's review findings, fixed once** (pull request `claude/wire-list-grid`)
  - Produced: a pull request body that said the page reads a paste "only" to tell a list from a block; a column typed
    where the list had none placed over a row's cells under a blank header; a failed reading that emptied the grid
    for any cause and then let a typed cell replace the pasted list; a guide line that said **Use pasted text** goes
    back to an empty grid; 32 px rows, each a tap target, on a 360 px phone; an XLSX that opens but can't be read
    answering 500 on the grid's route; a quoted CSV header taken for a block of cells; a docstring and dead styles.
  - Wrong: a row's own cell could change meaning; a busy demo or a lost connection read as a list that can't be read,
    and the person's list could be lost; the guide and the body said what the code does not do; a phone's cells were
    smaller than the 44 px AC24 holds tap targets to.
  - Caught by: the separate review of the pull request.
  - Decision: settled by the agent: each fixed once, behaviour fixes with a test pushed first; a new column goes past
    the widest row; a list that can't be read shows no rows and takes no edit until a new list, file or Start my own;
    a reading that does not come back keeps the rows and says so in the page's words, not the server's. Row height
    on phones was the owner's call, since only the approved grid theme sets it (design system rule 4): "Yes, 44 px"
    (2026-12-25), so the theme gives every grid 44 px rows under 600 px wide and 32 px elsewhere. No figure changes.
- **2026-12-25 — The demo hardening's review findings, fixed once** (pull request `claude/demo-hardening`)
  - Produced: a preview that shared the 60-a-minute budget with save and export; a line cap that refused an XLSX list
    with formatted empty rows far below it, which `main` read; a 200-warning cap and Ramp weeks bounds that applied
    locally too; requests that waited for the heavy-job slot while holding a pooled database connection; a Spanish
    README paragraph without the two-at-once line; "your last 50 runs" where the 5,000 cap can remove runs earlier.
  - Wrong: a person typing quickly on the demo could be blocked; a normal list was refused; local results and settings
    changed; a long wait could end in a pool timeout 500; the two languages and the wording said less or more than true.
  - Caught by: the separate review of the pull request.
  - Decision: settled by the agent: each fixed once, behaviour fixes with a test shown failing first; previews get 300
    a minute of their own; past 100,000 lines a blank line ends the list and a filled one is refused; the bounds and the
    warning cap apply on the demo only; the slot is taken before the session reads (an export hands its connection
    back first). No figure changes.
- **2026-12-25 — Hardened the public demo before it goes online** (pull request `claude/demo-hardening`)
  - Produced: a public demo that kept every visitor's saved runs and last inputs without end, took 12 MB requests
    and any number of them, ran every export and wire list side by side, and trusted the proxy for the cookie's
    Secure; a wire-list reader that capped only filled lines, stripped leading blank lines one copy at a time, filled
    an XLSX file's gaps cell by cell and read "nan" and "inf" as quantities; a one-run change that took a billion
    ramp weeks or a NaN under a blank entry; a chunked body over the limit that answered 400; a warning stored for
    every row.
  - Wrong: an anonymous visitor could fill the demo's disk, run it out of memory or keep its one CPU busy, and a few
    odd inputs ended in a 500 or an endless loop.
  - Caught by: the security audit before the demo's first deploy.
  - Decision: "Audit first" (2026-12-25). Settled by the agent: each finding fixed with a test shown failing on
    `main` first; the demo's limits (50 runs per visitor, 5,000 in all, 2 MB, 60 a minute per address, two heavy jobs,
    500 codes) and the bounds (Ramp weeks 1 to 52, 100,000 lines) are the agent's. No figure changes.
- **2026-12-24 — The User Guide covers every part of the app** (pull request `claude/guide-coverage`)
  - Produced: a guide that explained the math well but left out 76 of the app's 167 items (the app bar and its
    switches, the Reader's This week, the file and paste rules and their limits, Clear and Undo, the run's name, the
    Areas panel, the Saved results list, sign-in and the Accounts actions) and 31 more only in part; it called the
    Calculate tab "Run", listed the detail under the answer in another order than the screen, said the last Admin
    "cannot be removed" and told every role it is asked for the wire list; and app text that still named a "Run
    screen" in the method pick's saved note, the Defaults for a run setting and the reports' Inputs sheet.
  - Wrong: a reader could not find a control by the name the screen gives it, or trust the lines that were wrong,
    and the app named a screen that does not exist.
  - Caught by: the owner, passing on a reader's note; then the first-pass review and this inventory of every screen.
  - Decision: the owner's ask, that the guide "properly reflect each and every portion of the app", and "triple-check".
    Every item is in both guides by its on-screen words (the coverage table lists all 182: the first inventory's 167
    and 15 the separate review found); a test reads the tabs from `App.vue`, gives each a heading and holds 100
    on-screen names to both guides, the 16 that only a PowerUser or Admin sees to the guide's PowerUser part alone,
    each shown failing on a broken guide; the app text says "Calculate screen", with settings and notes saved earlier
    read in today's words, each with a test. No figure changed.
  - Then the separate review of this pull request found the guide still wrong in two places, This week's short figure
    given as (units a week at the limit) − (demand) and the ramp-up said to climb in the limiting area alone (the
    engine ramps every area but Engineering), seven items said only in part ("every other field" shows a default,
    the first Admin asked for on every switch to team mode, rows of a quantity "0", among them) and 15 not in the
    first inventory. Settled by the agent under the owner's ask: each fixed in both guides against the code, every
    named value in a formula bracketed, long sections split so each stays under the word limit, the worked examples
    word for word as before. To reverse a part, revert its paragraph in `en.md` and `es.md`.

- **2026-12-24 — The reports' capacity words, number formats and two metric cells** (pull request
  `claude/last-recheck-fixes`)
  - Produced: a fix whose Spanish PDF and workbook still said "Unidades a la semana, en el área que limita" and
    "… para 37 a la semana" where the answer card says "Unidades por semana…" and "… para 37 unidades por semana",
    with an English sentence in its own order; table numbers moved to General, so "1000" where the page shows
    "1,000"; and, left from `main`, a metric export printing a wire's per-foot price beside the unit "m" and the
    route length in feet under "(ft)" while the metric screen shows the price per meter and the length in meters.
  - Wrong: each made an export say something other than the screen.
  - Caught by: the separate review of this pull request.
  - Decision: settled by the agent under the owner's rule for this pull request, "exports must say exactly what the
    screen says": the capacity's answer and area lines take the page's `answer.*` and `side.hours` words (held to
    the locale files by `test_the_reports_words_are_the_pages`); each table number takes the page's thousands
    separator and decimals as its format, its value unchanged; a metric export prints the wire price as the page
    does (the per-foot price ÷ 0.3048, a plain cell) and the route length in meters ("Route length, all wire (m)",
    in the workbook `(drv_cable_ft)*0.3048`, the named cell still in feet); US exports are unchanged in these
    cells. No calculation changed. To reverse the metric part, set the material row's price back to
    `m.get("cost_per_unit")` and the counts row back to `_driver_label`/`drv_cable_ft` in `exports.tables()` and
    drop `test_a_metric_export_prints_the_wire_price_and_the_route_length_in_meters_as_the_metric_screen_does`.

- **2026-12-24 — The reports say what the screen says** (pull request `claude/last-recheck-fixes`)
  - Produced: CSV, XLSX and PDF reports that printed a method no one set as blank where the page's list says "sin
    fijar", and a product type renamed after the run by its shipped name where the page shows the new one; the
    sweep that followed found the English list printing keys as stored ("standard", "roll"), "True" and "False",
    the reports' own words for a labeling method, a curve, the rules, the list of defaults and the full tables'
    titles and columns, a job's count as "Jobs", a missing number as blank, "46.0" for the page's "46", and no
    ignored rows.
  - Wrong: a report a person reads beside the screen named the same thing in other words, or left it blank.
  - Caught by: the owner's last recheck on his Mac.
  - Decision: "Fix all three" (one of them here). Every export row now prints the page's words, held to the page's
    locale files and to the fixture the page's test writes, with tests through the server that fail on `main`; no
    figure changed.

- **2026-12-24 — The reports' changed settings in Spanish, and whole select choices on a phone** (pull request
  `claude/recheck-fixes`)
  - Produced: the Spanish CSV, XLSX and PDF listing a renamed shipped material's default in English ("Tape" → the
    typed name, "roll" → the typed unit) where the page's list shows "Cinta", and a typed name that matches a step
    name ("Crate") listed as that step's Spanish ("Huacal"); on the planner at 360 px, selects half a row wide that
    cut their choice short ("Por defecto (Arc…").
  - Wrong: the reports did not name what the page names, a typed name read as a name its configurator did not type,
    and a cut choice hides which default the run takes.
  - Caught by: the owner's recheck on his Mac.
  - Decision: "Fix all five" (two of them here). The reports' list prints the page's words, with a test through the
    server that fails on `main`; the separate review then found the first fix covered only catalog names and units
    ("stud", "percent", "table", "crate" still printed in English, "rollo" where the page shows "Rollo"), so the
    server now copies the page's whole rule and a test file the page's test writes, read by the server's test, keeps
    the two equal for every seed text and shipped word. On a phone the product, labeling, cutting and crew selects
    take a whole row and every select's words wrap, with the 360 px browser test now holding every select to its
    whole chosen option and the select on top of its box, shown failing on `main`.

- **2026-12-23 — The sample carries its own method** (pull request `claude/simple-first-screen`)
  - Produced: "This week" and the planner opening on the sample, which took the site's method like any order. On a
    fresh install no product type has a method (settled decision 1), so a first visitor, the demo included, met "a
    method isn't set" instead of the sample's answer.
  - Wrong: the first screen a new person sees showed a stop where the sample was meant to show what the app answers.
  - Caught by: a check of what a first visitor sees, put to the owner as a decision.
  - Decision: "Sample carries method" (only while the sample is untouched, as the cutting room's sample carries its own
    plies; an order of the person's own still needs the configurator's method) and "Point-to-point" (it fits the
    direct-wiring study the sample was checked against).
- **2026-12-23 — The planner filled from "This week" on a fresh install** (pull request `claude/simple-first-screen`)
  - Produced: "Open the full planner" carried the order's request body only. On a fresh install no product type has a
    method, so the body had no shop area to carry the people typed on "This week"; after the method was picked on the
    planner, the planner answered with 1 person in each area while "This week" answered with the people typed. The
    fill also replaced the planner's own inputs with no way back.
  - Wrong: the two screens showed different figures for one order, and the fill threw work away silently.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent, as the review asked: the people go along as typed, and the planner puts them in
    every people field but Engineering's once the pick gives the method's areas, as a person typing them there would;
    a fill that replaces the planner's own inputs shows the undo note, as loading the sample does.
- **2026-12-23 — Engineering known by its area only** (pull request `claude/simple-first-screen`)
  - Produced: "This week" took an area with an efficiency of 1 as Engineering, besides the area the method names.
  - Wrong: with a 100 % target efficiency every area has an efficiency of 1, so every area read as Engineering and the
    help line said more people in the shop areas would not help.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: Engineering is the area the method gives its engineering lines, nothing else.
- **2026-12-23 — The short footer** (pull request `claude/recheck-fixes`)
  - Produced: a page footer that named the author, then the fonts, the icon sets and their licences; and a PDF
    footer that named the app and the author.
  - Wrong: the page's footer was too long and said more than a footer needs; the two footers did not say the same.
  - Caught by: the owner's feedback, Dec 23.
  - Decision: one short author line, "Made by Manuel Campos for the manufacturing industry" ("Hecho por Manuel Campos
    para la industria manufacturera"); the font and icon credits moved to the README's Credits, beside their licence
    files.
- **2026-12-23 — Two Spanish-page gaps the recheck found** (pull request `claude/recheck-fixes`)
  - Produced: the Dec 23 sweep fixes, which left two words of the page in English: the work lines table's
    "Percent" on its three percent lines (the reports print "% de Ensamble"), and the note in the edit box of
    "Defaults for a run" (the setting above it reads in Spanish).
  - Wrong: the Spanish page is meant to read in Spanish throughout (`docs/SETTLED.md`, Dec 22, the face, item 3).
  - Caught by: the owner's recheck of all four calculators on his Mac.
  - Decision: settled by the agent: the table names the stages as the reports do, in both languages; the edit box
    shows the note as the page reads it and saves a shipped note unchanged; each with a test.
- **2026-12-17 — Let a configurator save the method tables, and kept the PDF from failing on them** (the build
  pull request)
  - Produced: a settings check that compared every row of a table with its first row, and a PDF export that put
    each changed setting's whole value in one table cell.
  - Wrong: the method steps differ row by row, so the Method tables setting was refused on every save and every
    one-run change, even unchanged; once it could change, the PDF export of that result failed, since the whole
    table is taller than a page.
  - Caught by: a user test with a published study's figures, run at the owner's request.
  - Decision: settled by the agent: each row is checked against its own old row, an over-long PDF cell is cut and
    says the CSV and XLSX carry the whole value, both with a test.
- **2026-12-16 — Hardened the first build before its first push** (the build pull request)
  - Produced: a working calculator whose server trusted any Host header, wrote CSV cells as given, accepted "inf",
    "nan" and unbounded inputs, let anyone retry a password without limit, and showed configurators' change notes to
    every role.
  - Wrong: a page on another site could reach the local server through a renamed host; a CSV cell could start a
    spreadsheet formula; a large or odd request could end in a 500; a change note could show a rate to a Creator or
    Reader.
  - Caught by: the security audit, run by the agent at the owner's request.
  - Decision: settled by the agent: each finding fixed with a test, and the finite-number pattern given a guardian.
- **2026-12-16 — Left the conventions note's copy out and fixed what the review found** (the build pull request)
  - Produced: a word-for-word copy of the conventions note, default-setting notes that pointed to the owner's own
    sheets, settings that could end in a 500, two result fields nothing showed, and tests looser than the spec's
    tolerances.
  - Wrong: the copy named the owner and private places; the notes named sources that are not published; the 500s
    and orphans break the definition of done; the tolerances were not the spec's.
  - Caught by: the publication check and the reviewer agent.
  - Decision: the copy waits on the owner (D13 in `SPEC.md`); the rest settled by the agent and fixed with tests.

- **2026-12-19 — Fixed nine findings from the owner's hands-on test of the rebuild** (the build pull request)
  - Produced: a guide whose capacity examples assumed plan year 2027 while a blank field takes the current year; XLSX
    "Limited by" sentences that named the limiting area as text; an empty answer card that hid why there was no
    answer; defaults marked as typed on the Inputs sheet; default headcount worded as "people needed"; a blank product
    type in the saved list; numbers lines that missed by a digit when worked by hand; PDF math broken mid-word; and a
    Spanish title and product picker cut at phone width.
  - Wrong: each one shows something the code does not make true, or hides what the reader needs.
  - Caught by: the owner's hands-on test, as a Production Planner.
  - Decision: settled by the agent: every example names its plan year; the limiting area is a formula; the card names
    the cause; the numbers lines carry the decimals a hand check needs; lines break only at spaces; each with a test.

- **2026-12-23 — Fixed what the review found in the sweep fixes** (pull request 9)
  - Produced: a saved list that showed the sample's name in the language of the page that saved it; export file names
    that turned Spanish letters into "-" and so changed the hand-off file's name for an accented run name; a crash fix
    and an older-result fix with no test shown failing first; two copies of the solo user's check; and older results
    filled from today's seed instead of the value their run took.
  - Wrong: the list and the file names show something other than what the page and earlier versions wrote; an
    untested fix defends nothing; a seed that one day ships another crew would list a change nobody made.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the list reads the sample's name in the page's words, the header keeps an ASCII
    name with the accents dropped and the full name in `filename*`, the solo user has one helper, older results fill
    from the run's fallback; each with a test shown failing on `main`.

- **2026-12-24 — Fixed the phone width and the English left on Spanish pages** (the phone-width pull request)
  - Produced: tabs 26 px tall and app bar buttons 36 to 42 px at 360 px, 12 and 13 px text on the full planner, a
    Spanish setting's value squeezed to a letter per line beside its long name, and the shipped catalog's example
    names and units ("Wire, 10 AWG", "Tape", "roll") in English on the Spanish page and in its reports.
  - Wrong: a phone user mis-taps small targets and cannot read small or letter-wide text; the Spanish page is not
    Spanish throughout (settled Dec 22, 3).
  - Caught by: the owner's final sweep on his Mac, at 360 px in both languages.
  - Decision: "Yes, send the fixes". The phone sizes are settled by the agent, with a 360 px browser test of every tab
    in both languages; the shipped names read in Spanish and a name or unit that is not word for word a shipped one
    stays as typed, with tests.

- **2026-12-24 — Fixed the guide's example boxes, the workbook's thousands and the percent columns** (pull request
  `claude/final-four`)
  - Produced: guide example boxes that kept each line whole and scrolled sideways, so 5 of 8 in English and 7 of 8
    in Spanish cut their lines at 360 px; a workbook whose conditions ("1250 units a week", "1500"), Inputs sheet
    (1250, 2383.8, 3983) and math counts printed General's figures where the screen and the PDF print "1,250"; and
    reports that titled the ramp-up's and the material's percent columns "Efficiency %" and "Waste %" where the page
    titles them "Efficiency" and "Waste" and puts "%" beside each number.
  - Wrong: a phone reader cannot see the expected answer without a sideways swipe; the exports do not say what the
    screen says (settled Dec 24, AC25).
  - Caught by: the owner's final recheck on his Mac.
  - Decision: "Fix all four". Settled by the agent: the boxes wrap at their edge on a phone (at 1280 px every line already fits), with a browser check
    of every box at 360 and 1280 px in both languages; every number cell takes the page's separator and decimals, a
    figure alone stays a number and a figure in a sentence goes through FIXED; the percent columns take the page's
    titles and the "%" moves beside each number (in the workbook, into the cell's format, so the cell stays a number;
    in the CSV, after the full-precision figure). Each with a test shown failing on `main` first. No figure changes.
  - Review of the pull request (Dec 24): the PDF check of the Waste column matched "10 %" anywhere, which the
    conditions already print on `main`; it now reads each material row's own Waste cell, shown failing on `main`'s
    exports. The Spanish PDF material table, already so on `main`, broke "Desperdicio" and "Unidad" mid-word, and the
    English one "Consumable" and "2,103,062.50": the item column, whose names wrap between words, gives the kind,
    unit, per week and waste columns the width to hold each whole, with a test of every word in both languages. The
    workbook's decimals are fixed when the file is made, an accepted behaviour (D36). SETTLED.md records the three.
    Display only; no figure changes.

- **2026-12-24 — Kept every PDF table word whole and printed the math's thousands** (pull request
  `claude/last-four`)
  - Produced: PDF appendix tables that broke numbers and heading words across lines: 19 work-line rows read
    "1,603.15" / "75", the Spanish headings "Personas" and "Conteo" and the English "person-week" split mid-word, and
    the legacy table "11,144.365808"; and math numbers lines that wrote "((1500) × (46))" and "= 1164.95 min" with no
    thousands separator, on the screen, in the PDF and in the workbook's Numbers column alike, where every other
    number of the page reads "1,500".
  - Wrong: a split number reads as two figures; the math does not print a figure as the rest of the page does.
  - Caught by: the owner's final recheck on his Mac.
  - Decision: "Fix all four, then done". Settled by the agent: each PDF table keeps its column shares, and a column
    too narrow for its longest word (a number, or a heading word in bold) takes the width it needs from the columns
    with room to spare, so a cell wraps only between words, tested on every table in both languages, US and metric,
    with and without costs. The math's numbers lines and step results take the page's thousands separator wherever
    a reader sees them (the screen's math, the planner's quick gap, the PDF, the workbook's Numbers column); the
    workbook's live formulas keep their plain constants, so no value changes. The brief asked to match the screen,
    and the screen's math printed no separator either, so the screen's math changed with the reports, checked in the
    browser in both languages. The guide's example boxes already kept each number with its unit at 360 and 1280 px;
    a browser check now holds that. Each fix with a test shown failing on `main` first. Display only; no figure
    changes.
  - Review of the pull request (Dec 24): the guide's "Expect minutes per unit: 8460.6", in both languages, was the
    one guide number of 1,000 or more with no thousands separator, where the screen, the PDF and the workbook print
    "8,460.6". This is a guide text change, separator only: both lines now read "8,460.6", the example's parser reads
    the grouped value, and a test holds every guide number of 1,000 or more to its separator (years excepted), shown
    failing on the branch first. The math numbers test now also runs metric and without costs. No figure changes.

- **2026-12-31 — The README says what the capacity figures mean and that a core app runs without them** (this pull request)
  - Produced: the README's hand-off section naming ALB-SAM as the reader of the capacity block, without saying a core
    app runs without it, and without saying the units a week are at the target efficiency after the ramp.
  - Wrong: it narrowed the owner's Dec 31 rule to one app and left two field meanings out.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: both READMEs (English and Spanish) now say a core app, such as ALB-SAM, compares
    its plan with the block, runs without it, and the calculator stays an optional add-on; `units_per_week` is at the
    target efficiency after the ramp and people needed are rounded up to a tenth. One test now finds the engineering
    flag by its own opening words.
