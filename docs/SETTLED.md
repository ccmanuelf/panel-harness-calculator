# Panel harness calculator: settled decisions

The decisions this calculator is built on, one line each: what was decided, why where it matters, and when. A review
finding that conflicts with a line here is a settled choice, not a fault. Every rule is read by its purpose, not its
exact words. No private values live here. Follows the calculator conventions note v1.4 (docs/CONVENTIONS.md). Updated
Jan 1, 2027.

## Method and values

1. Method has no single default: a configurator sets it per product type, and capacity is reported per area (Dec 16).
   Why: plants run both formboard and direct wiring on racks, panels and doors, in large shares. The untouched sample
   carries its own method, for its run only (Dec 23, below).
2. A sub-bundle is a branch to one device, any gauge; an optional column overrides; a legacy per-row option stays
   (Dec 16). Why: custom jobs mix gauges in one bundle.
3. Elevations are depth levels of the mounting area, from three sources labeled "mounting layout", "estimated count"
   and "level column" (Dec 16). Why: device positions arrive before the devices, so counts are mostly estimated.
4. Jumpers are counted from marked rows, otherwise from an estimated count the user types (Dec 16).
5. Tie wraps come from bundle length and a spacing set per method; tie waste applies to the material count only, labor
   counts applied ties (Dec 16). Why: ties are consumables that get wasted.
6. Engineering is 0.10 min per cable foot (Dec 16). Why: the time goes to reading diagrams, and the standard is set for
   people not yet fully proficient.
7. A ramp period is a week; it divides standard hours by that week's efficiency, on assembly only, not engineering
   (Dec 16). Why: the engineering standard already allows for learning.
8. Wire waste 10%, set per product type (Dec 16).
9. Labeling and wire cutting methods are picked per job by everyday users; automatic cutting is 0.06 min per wire,
   configurable and flagged as an estimate (Dec 16).
10. Demand and capacity are in units per week, with hours visible as the working detail (Dec 16).
11. Hours per week default to the legal maximum for the plan year, set per area (Dec 16).
12. Wire stays in feet, the unit wire is issued in; the metric switch shows meters (Dec 16).
13. Capacity is reported separately for the formboard area and the panel area; elevation sources in the order level
    column, estimated count, mounting layout; tie spacing 3 in on formboard and 6 in on direct wiring, plus 10% tie
    waste; a warning when automatic cutting is picked on formboard (Dec 18).

## Shared by the four calculators

1. The calculators serve BOM usage and capacity planning with realistic estimates from good, configurable defaults,
   not the exact truth (Dec 14). It is not a switch: every result and every export shows every section (Dec 19).
2. Only PowerUser and Admin see or change rates and costs; other settings are read-only to Creator and Reader (Dec 14
   and 15).
3. Public means logic, minutes and generic names; rates and prices are flat round placeholders; examples are made up or
   come from published studies; real values are never in a repository (Dec 16).
4. Public wording is generic: no company or client names. Data that implies a process is fine. The author's name
   stays (Dec 16).
5. MIT licence (Dec 16).
6. Capacity is stated in output units; hours stay visible as the working detail; each reduction is one named setting,
   applied once (Dec 16).
7. Estimates carry a flag and a source tag; the visual standard's range rule is for repeated-run results, so it does
   not apply (Dec 16).
8. The guide carries one general note: built on published methods, checked against published studies, defaults are
   starting points. Not a source list, not a source per value (Dec 17).
9. Change notes are kept with each settings version and readable in the saved history; they are not shown on the main
   screens (Dec 17).
10. Results show their logic as named formulas with parentheses around every group (redundant ones too), bracketed
    numerators and denominators, and long formulas split into named steps. On screen: plain-word names plus a line
    with the run's numbers. XLSX: code-style names with live formulas (Dec 19).
11. Accessibility, focus, contrast and wrong numbers are always faults; nothing here settles them.

## Settled in the Dec 19 rebuild

1. The page opens on a sample: a 500-wire control cabinet shaped like the average cabinet in a published study of
   control cabinet manufacturing, labeled generically. Its note shows while the sample is untouched; after any change
   it reads "The system is configurable to be adapted to your custom requirements and shop conditions".
   Since Dec 21 the note follows the sibling calculators' style: "Based on a published industry study of control
   cabinet manufacturing, and checked against other published examples. Shaped like its average cabinet of about 500
   wires; the devices, gauges, lengths and terminals are made up." Since Jan 1, 2027 it says the cabinet is "built by
   an experienced crew" (below). The study gives the cabinet's size; the device
   list, gauges, lengths and terminals were generated for the sample. The check: on the formboard method table with
   the first labeling method, the sample's minutes to kit and cut, mark, trim, fit and crimp, and connect and torque a
   wire (two terminations) come to 5.97 before allowance, within 1% of a second published estimating guide's 6. That
   guide counts direct wiring only, so it says nothing of formboard forming, engineering or the allowance. Since the
   sample runs point-to-point (Dec 23) the check that stands is on that table, with the experienced crew the sample
   carries since Jan 1, 2027: labeling, cutting, wiring, trim, fit and crimp, and connect and torque come to 6.64 min
   a wire before allowance, 11 % over the same guide's 6.
2. Only the wire list is required. A blank field takes the "Defaults for a run" setting (one unit a week, one person
   per area, the first product type and the first labeling and cutting methods; the plan year is the current year),
   and the result lists every value that came from there.
3. When a run stops because its product type has no method, a PowerUser or Admin can pick the method right there; the
   pick saves a settings version, as any settings change does. Everyday users see who can set it. Decision 1 stands:
   there is still no default method.
4. The guide has a part for PowerUser and Admin, shown only to them, with its own worked examples, checked by a test.
5. The PDF and XLSX follow the shared report layout: a cover with one line per answer, sections that stand alone
   (capacity, labor per unit, material per unit, and cost per unit for PowerUser and Admin), then the full tables.
   Since Dec 22 (the face): capacity, material per unit, labor per unit, cost per unit (`SPEC.md` D26).
6. Cost per unit is labor cost plus material cost; the hand-off file never carries either.

## Settled Dec 22 (after the Dec 20 blind test)

1. A crew setting per job, learning or experienced. Learning stays the default, since the Dec 16 reasoning chose
   minutes for people not yet fully proficient (rotation and turnover). Experienced works the per-wire handling steps
   at a pace setting, 33 % of the table minutes by default, marked as an estimate. Since Jan 1, 2027 the
   point-to-point wiring step is one of them (below). Why: the table minutes per wire run about 3 times what the published
   study measured (Open, below), so a third is the starting estimate; replace it with your own measured pace.
2. Engineering is done once per job and spread over the job's units, marked "once per job". Why: plotting, board
   setup and diagram reading happen once for a design, not for every unit.
3. Allowance, target efficiency and ramp-up each still apply once, for either crew; the crew pace changes the minutes
   of the steps it names, and the percent lines (inspection, weighing) follow their base.

## Settled Dec 22 (the calculator's own face)

1. Its own mark: a multi-pin connector with three wires gathered by a tie, on a gold tile, one of the family of four.
2. A run names the panel or product it is for, and a description: on the answer, the PDF, the XLSX and the CSV, never
   in the math; the hand-off file is unchanged.
3. Spanish throughout on the Spanish page: settings, notes, units, the messages the app itself writes and the field
   checks (the framework's "Not Found" stays English); the hand-off file stays English for the programs that read it.
4. Order: the week (capacity and people), then material to kit, then minutes (engineering once per job), then cost.
5. Parts shown beside a total add up to the total as shown.

## Settled Dec 22 (the owner's check on his own data)

His check on his own database found four gaps that a fresh database hides or the browser tests did not look for:
1. A shipped note a later version reworded reads in today's wording, so the Spanish page can translate it; a note a
   PowerUser or Admin wrote stays as written.
2. The field names and shipped keys and names inside a setting's value (product types, areas, methods, steps, stages,
   counts, sizes) read in Spanish on the Spanish page; the catalog's parts, items, codes and gauges stay as written
   (since Dec 24 the shipped part and item names read in Spanish too; below).
3. The full tables follow the sections: capacity (areas, then the ramp-up), material, labor, then the wire list's
   counts both come from.
4. The math ends with labor and material as the answer shows them, so a reader sees how 22.985 becomes 22.98.

## Settled Dec 23 (the owner's sweep of all four calculators)

1. A result saved by the previous version on an older store no longer lists the crew and the units in a job as changes
   nobody made: an entry a later version added reads, on read, as the value its run took while the entry was missing;
   the saved result is not rewritten.
2. The words the sweep found in English on the Spanish page read in its language: field and step names in a change
   list, the blank run name, the sample's words, who saved a version, field names in a refused value and export file
   names. A name a person typed stays as typed unless it is word for word the blank name's or the sample's words; the
   hand-off JSON stays English with its own file name.
3. A fresh database still gives no answer until a method is picked per product type (decision 1); the page names the
   product type, shows a PowerUser or Admin the pick right there and tells anyone else to ask one. Since the same day
   this holds for an order of the person's own; the untouched sample answers on its own method (below).

## Settled Dec 23 (the owner's recheck and his footer feedback)

1. The footer names the author and the industry and nothing more: "Made by Manuel Campos for the manufacturing
   industry", on the page and on every PDF page. The font and icon licences stay in the README's credits and the
   licence files.
2. On the Spanish page, a percent work line reads as the reports print it ("% de Ensamble"), and a setting's edit box
   shows a shipped note in Spanish; saved unchanged, the note stays as shipped.

## Settled Dec 23 (the sample's own method)

1. While the sample is untouched it carries its own method, point-to-point wiring, for its run only, on "This week"
   and on the planner, even where the site set another method, the way the cutting room's sample carries its own
   plies: a first visitor, the demo included, meets the sample's answer, not the method stop (the owner: "Sample
   carries method", "Point-to-point"). Point-to-point fits the direct-wiring study the sample was checked against. The
   result names it as the sample's own, for this run only. Any change makes the order the person's own, which takes
   the method a configurator sets, or meets the method stop. Since Jan 1, 2027 it carries its own crew too (below).

## Settled Dec 24 (the owner's final sweep at phone width and in Spanish)

1. At 360 px every tab fits: nothing passes the screen's edge, every tap target is at least 44 px, no text is under
   14 px, no word breaks a letter per line and the app's title is not cut. The desktop layout and the quick screen's
   own layout are unchanged.
2. The shipped catalog's example names and units read in Spanish on the Spanish page and in its reports ("Cable, 10
   AWG", "Cinta", "rollo"); a name or unit that is not word for word a shipped one stays as typed, in both languages,
   part codes and gauges stay as they are, and the hand-off file stays English.

## Settled Dec 24 (the owner's recheck on his Mac: "Fix all five", Dec 23)

1. The Spanish reports' list of settings that differ prints each value in the words the page's list prints, capitals
   included: a renamed "Tape" reads "Cinta" → the typed name, and a shipped unit, style, kind, source or step id reads
   as on the page ("Rollo", "Perno", "Porcentaje", "Tabla", "Huacal"). A catalog name that is not word for word a
   shipped one stays as typed; the English reports and the hand-off file are unchanged. A test file the page writes
   and the server's test reads keeps the two rules equal.
2. At 360 px a select shows its whole chosen option: on the planner the product, labeling, cutting and crew selects
   take a whole row, and every select's words wrap where they need more than a line, in both languages, with no
   wording changed. The desktop layout is unchanged.

## Settled Dec 24 (the owner's last recheck on his Mac: "Fix all three", Dec 24)

1. The exports say exactly what the screen says. The CSV, XLSX and PDF print every value, name and label the page's
   result shows in the page's words, in both languages: a method no one set reads "not set" ("sin fijar"), not
   blank; a product type reads by its name in the settings in use, so a type renamed after the run reads the same
   on the screen and in its reports; the English list of settings that differ reads a key as plain words; the list
   of defaults, the full tables, the methods, the curve, the rules and the ignored rows read as on the page; the
   capacity answer and each area's line read as the answer card and the area tiles ("Unidades por semana, en el área
   que limita", "… para 37 unidades por semana."). A workbook table number shows the page's thousands separator and
   decimals ("1,250", "2.5"); since "Fix all four" every workbook number cell does (below). A metric export prints a
   wire's price per meter and the route length in meters, as the metric screen does; a US export keeps the foot. The
   figures, the CSV's full precision, the workbook's values and the hand-off file are unchanged.

## Settled Dec 24 ("Fix all four", the owner's final recheck on his Mac)

1. On a phone the Guide's worked-example boxes wrap at their edge, so each reads whole with its expected answer at
   360 px, in both languages; the examples' text is unchanged and the desktop is unchanged.
2. Every workbook number cell carries the page's thousands separator and decimals ("1,250"): the conditions, the
   Inputs sheet and the math's counts as well as the tables. The decimals are fixed when the file is made (D36).
3. The ramp-up's and the material's percent columns are titled "Efficiency" and "Waste" ("Eficiencia",
   "Desperdicio") and put "%" beside each number, as the page does: in the CSV after the full-precision figure
   ("17 %"), in the XLSX as a number with `" %"` in its format, and in the PDF. In the PDF material table every word
   reads whole on one line ("Desperdicio", "Unidad"). No figure changes.

## Settled Dec 23 (the public demo, for all four calculators)

1. One switch, `CALCULATOR_DEMO=1`, off by default, puts the app online as a public demo; off, the app behaves as before
   (its existing tests pass unchanged). Each browser is its own anonymous visitor, a PowerUser, by a cookie: its saved
   results, their exports and its last inputs are its own. No sign-in, no team mode, no saving of settings ("Own run
   only, otherwise it would be very confusing for each user."): a value changes for that visitor's run only, the method
   pick included. On a host whose disk does not persist (Render's free web services lose it on sleep, restart and
   redeploy) nothing is kept past that. The line above every screen is the owner's: "Public demo: nothing is kept. Run
   and export as many times as you like." No figure changes (`SPEC.md` D37).

## Settled Dec 31 (the capacity answer in the hand-off file)

1. The hand-off file sends the calculator's capacity answer in an optional `capacity` block, copied from the saved
   result, never worked out again, with no rate or cost; a file with it is format version 2, under the conventions
   note v1.4. The owner's "Yes, that is fine." (Dec 31). The page and the reports are unchanged (`SPEC.md` D40).
2. Once a core app has taken in a calculator's data, the core app's answer takes precedence, and it may differ from
   the calculator's with variables or cases the calculator does not have; that does not make the calculator wrong
   (the owner, Dec 31). The core apps run without the calculators, which stay optional add-ons.

## Settled Jan 1, 2027 (the sample's first answer, after the audit of that day)

1. The point-to-point wiring step joins the steps with a learning cushion, so the experienced crew works it at its
   pace. Why: it is 74 % of point-to-point's minutes a wire, and the Dec 22 list left it out only until a published
   figure checked it; a published estimating guide now does, on the standard product type (11 % over). An experienced
   order of the person's own on point-to-point paces it too, on every product type. A store still holding the old
   shipped list, unchanged, reads the new one; a list someone saved stays, the old one included (`SPEC.md` D41).
2. The untouched sample carries its own crew, experienced, as it carries its own method, for its run only; the result,
   the reports and the planner name it as the sample's own. An order of the person's own still takes the learning crew
   by default (Dec 22, item 1 stands). The owner: "Sample experienced", his pick among three options. Why: the
   sample opened on 191.6 paid hours for one 500-wire cabinet, about 5 times the study it is shaped like; it now opens
   on 80.9 h, "Yes, 0.71 units a week to spare" in 2027, near both published figures.
3. The sample note says the cabinet is "built by an experienced crew", so its "checked" claim is true of what it runs.

## Open, not faults yet

- The default minutes per wire run about 3 times what the published study measured (the learning crew; the sample
  shows a little under 17 on formboard). Since Dec 22 the experienced crew answers it for the per-wire steps, and since
  Jan 1, 2027 for the point-to-point wiring step too; whether the learning crew's minutes also overlap the target
  efficiency and ramp-up (both model people slower than the standard) is the owner's to decide.
