# User Guide

This calculator turns a control panel's wire list into work minutes per unit, the units a week each area can build, the people a demand needs, and the wire, terminals and tie wraps per unit. It aims at a very good, realistic estimate from good default values, not an exact figure, and every number shows where it came from.

The calculator is built on published methods, and its results have been checked against a published study. Every default is a starting point: a PowerUser or Admin can change any of them to fit your shop.

## The app bar and the tabs

The app bar along the top names the calculator and shows **API connected**, or **API not reachable** when its backend does not answer; it checks again when you come back to the page. Its switches are kept on this device: **ft / m** (feet or meters) for every length the screens and exports show, **EN / ES** for the language, **Dark**, and **Motion**, which starts off when the device asks for less motion. On the narrowest phones the **ft / m** switch moves to the tab row.

The tabs are **This week**, **Calculate**, **Saved results**, **Settings**, **Accounts** and **Guide**. A Reader has no **Calculate** tab, and only an Admin has **Accounts**. Beside the tabs the app says who is using it: "Solo mode: you are Admin", or your name and role in team mode, with **Sign out**. If the page cannot reach its backend at all, it says so: check that the backend is running, then reload the page.

## This week

The app opens on **This week**, for every role, with one question: "Can my crew build N units this week?" It takes three things: **The job's wire list** (pasted, or a file from **Choose a file**, with **Route lengths in** feet or meters), **Units this week**, and **People in each shop area**, the same number in each shop area of the method (formboard and panel, or panel alone); Engineering keeps its setting. The rest comes from the current settings, as a blank field on **Calculate**, the full planner, and gives the same figures. This screen has no pick of product type, method, labeling, cutting, plan year or crew.

The sample comes first (1 unit, 3 people) on its own method, point-to-point, with a note on where it comes from, until anything changes. **Start my own wire list** clears it; **Bring the sample back** returns it. A job of your own takes the method a PowerUser or Admin sets, like this example's formboard.

A Reader sees no inputs: a note says a Creator, PowerUser or Admin enters the job, and **Open saved results** goes there.

## This week's answer

The answer is **Units a week your crew can build**, at the limiting area, with the people the demand needs there. Under it, "Yes" with the units a week to spare, or "No" with the units short: (units a week at the limit) − (demand). When short, a line says whether more people in that shop area would raise it, or Engineering sets the pace. Then the condition it holds under, and **Each area**: units a week, hours per unit, hours a week per person and people needed, the limit marked **Limit** and Engineering "at its setting". A number that cannot be read stops the answer and is named. The screen uses the current year; this example, 2027.

```simple
Wire list: sample
Method: formboard
Units this week: 2
People in each shop area: 3
Plan year: 2027
Expect units a week at the limit: 1.42
Expect units a week short: 0.58
Expect formboard area people needed: 4.3
```

## See how it's figured

**See how it's figured**, closed at first, lists **What it uses** (the product type and method, plan year, hours a week per person, Engineering's people, target efficiency, crew, labeling and cutting methods and units in the job) and each step with this week's numbers. Its last button, **Open the full planner**, takes this job to **Calculate**, for material, work lines, ramp-up, saving and exports.

A job of your own on a product type with no method yet stops: a PowerUser or Admin picks it on the full planner, which **Open the full planner** opens with the job; anyone else is told who sets it.

## Calculate a wire list

Open **Calculate**. It opens with the inputs you last saved, one-run changes aside; the first time, it shows a sample: a 500-wire control cabinet shaped like the average cabinet in a published study, with its note. Press **Start my own** to clear it, or **Load the sample** to see it again. **Clear** empties your own inputs after asking "Clear every field?": **Clear** or **Keep editing** (Escape keeps them too).

Loading the sample or opening a job from **This week** over your own inputs, or clearing them, shows a note with **Undo** for 5 seconds. It stays while the pointer or the focus is on it; Escape or your next edit closes it.

The **Step-by-step guide** switch, **On** or **Off** and kept on this device, starts on and shows one line on what to do next: paste the list, fix a problem, pick a method, or press **Save**.

The answer, units a week at the limiting area, updates while you type. Nothing is saved until you press **Save**.

## The fields on Calculate

Under **The panel**, only the **Wire list** is needed, marked with a star. Every other field shows its default in grey, and a blank field takes it; the result lists each one under **Filled with defaults**. **Name of this run** (blank reads "Untitled run") names the result in **Saved results**. **Panel or product** and **Description**, one short line each (up to 120 and 240 characters), say what the numbers are for: the answer and every report name them, or say the run names none; they never change a number.

Then **Product type**, **Demand, units a week**, **Plan year** (blank takes the current year), one **People** field for each area of the product type's method, **Estimated elevations**, **Estimated jumpers**, **Labeling method**, **Cutting method**, **Crew** and **Units in this job**.

## The wire list

One row per wire, or per group of identical wires with a quantity: from device, point and terminal type; to device, point and terminal type; gauge, color, quantity, route length inside and outside the panel, group, and optionally a sub-bundle and a level. A row to JUMPER is a jumper, a row to GND a ground, and a terminal type BARE is a bare end with no terminal. A blank quantity counts as 1.

Elevations come from the list's Level column, one per distinct level; without one, from **Estimated elevations**; then from the product type's mounting layout setting; else 0, with a warning where the method counts elevations. Jumpers are the rows to JUMPER; without any, **Estimated jumpers**.

## Pasting or choosing the list

The first line holds the headers, in any order and any case. It needs at least From device, To device, Gauge, Qty and Route inside; the app names any that are missing. Paste rows from a spreadsheet (tab-separated) or CSV text, or press **Choose a file**: CSV, TXT or TSV, or XLSX, whose first sheet is read. **File: name** shows the file in use; **Use pasted text** goes back to the box. An XLSX file over 5 MB, or one that expands past 50 MB, is refused, and so is a list over 20,000 lines. Blank rows and rows with no gauge, no devices or a quantity of 0 are listed as ignored.

**Route lengths in** sets the list's unit, feet or meters. A new list follows the **ft / m** switch at the top; a list already typed keeps its unit. The math runs in feet, because the time standards are per foot.

## When the answer stops

If a field is not a number, or the wire list cannot be read, the answer stops and the panel lists why under "The answer stopped. Fix these:"; the answer comes back once it is fixed. A run also stops until its product type has a method, point-to-point or formboard: a PowerUser or Admin picks it right there; anyone else reads "Ask a PowerUser or Admin to set it." If the settings in use hold a value the calculation cannot use, such as a zero, the answer says so, and a PowerUser or Admin checks the settings that differ from the defaults.

## The answer and the Areas panel

The answer card leads: **Units a week, at the limiting area**, then the limiting area and the people the demand needs there. A bar and its line set the demand against that capacity; the card turns to a warning look when the demand is above it. The card names the panel or product, carries the sample note while the sample is untouched, and stays as a slim bar at the top while it is scrolled out of view. **See the math** opens the math and takes you to it. **Save** keeps the result ("Saved as result N."), then reads **Saved** until something changes.

With no wire list yet, the card asks for one, and **Areas** waits for an answer. Beside the card, **Areas** shows each area as a tile: its units a week, hours per unit and people needed, the limit marked **Limit**. Under them, **One unit takes**: wire, in feet or meters as the switch says, terminals, tie wraps and work minutes, and for PowerUser and Admin the cost.

## How the minutes are worked out

Each work line is (count) × (minutes per occurrence) × (1 + (allowance ÷ 100)). The count comes from the wire list: wires, wire ends, bundles, sub-bundles, jumpers, elevations, route length or tie wraps applied. A line given as a percent takes that percent of a stage's standard minutes. Each stage's lines belong to an area, set by the product type's method: point-to-point builds in the panel area, formboard builds the harness in the formboard area first.

The worked example is the small made-up list that ships with the app, on the default settings with 15 % allowance. Every example in this guide uses plan year 2027 (46 hours per person-week): type 2027 in the Plan year field to follow them, since a blank one takes the current year.

```example
Wire list: example
Method: formboard
Demand: 4
Plan year: 2027
People per area: 1
Estimated elevations: 2
Expect minutes per unit: 224.9944
Expect engineering minutes: 88.6305
Expect formboard area minutes: 78.705
Expect panel area minutes: 57.6591
```

## The crew and the units in a job

The table minutes are set for a crew still learning the work. When the crew is experienced, pick Experienced: the per-wire handling steps (kit and cut, trim, fit and crimp, lacing and the buzz test on formboard; trim, fit and crimp and the buzz test on point-to-point) take (table minutes) × (experienced crew pace ÷ 100), 33 % by default. Other counted lines keep their minutes, percent lines such as inspection follow their base, and the allowance, target efficiency and ramp-up still apply once each.

Engineering is done once per job: its lines show (job minutes) ÷ (units in this job), marked "once per job", and the math shows the whole job's minutes. With one unit, that unit carries all of it.

```example
Wire list: example
Method: formboard
Demand: 4
Plan year: 2027
People per area: 1
Estimated elevations: 2
Crew: experienced
Units in this job: 4
Expect minutes per unit: 133.3091
Expect engineering minutes: 22.1576
Expect formboard area minutes: 54.9195
```

## Capacity and the limiting area

An area's hours per unit are (minutes ÷ 60) ÷ (target efficiency ÷ 100); Engineering works at full efficiency. Units a week are ((people) × (hours per person-week)) ÷ (hours per unit), and the area with the fewest is the limit. People needed are ((demand) × (hours per unit)) ÷ (hours per person-week), rounded up to a tenth. Hours per person-week default to Mexico's legal maximum for the plan year (48 in 2026, falling by 2 each year to 40 in 2030).

```example
Wire list: example
Method: formboard
Demand: 4
Plan year: 2027
People per area: 1
Estimated elevations: 2
Expect formboard area units a week: 29.81
Expect units a week at the limit: 29.81
Expect formboard area people needed: 0.2
```

With point-to-point the same list builds in the panel area, and Engineering becomes the limit:

```example
Wire list: example
Method: point-to-point
Demand: 4
Plan year: 2027
People per area: 1
Estimated elevations: 2
Expect minutes per unit: 431.4823
Expect units a week at the limit: 11.43
Expect panel area units a week: 12.35
```

## Ramp-up

For a new product, the limiting area's efficiency climbs to the target over the ramp weeks, on a linear, slow or quick curve. Each week's hours per unit are the standard hours ÷ (that week's efficiency ÷ 100), so its units a week and people needed follow. Engineering does not ramp.

## Material

Wire per gauge is (route length) × (1 + (wire waste ÷ 100)). Terminals per code are the wire ends that use them plus the spare per type. Tie wraps follow the tie spacing along each sub-bundle's longest route, plus the tie waste, split by size and rounded up to whole pieces.

```example
Wire list: example
Method: formboard
Demand: 4
Plan year: 2027
People per area: 1
Estimated elevations: 2
Expect wire per unit: 25.85 ft
Expect terminals per unit: 14
Expect tie wraps per unit: 69
```

## The math behind every number

**See the math** opens each formula with every value named and every group in brackets, then the same formula with this run's numbers. Long formulas are split into named steps. The math, the tables and the exports carry the full value and round only for display, so they agree to the last digit shown.

The math and the five full tables under the answer start folded, so the answer comes first: the math opens with **Show how this was calculated** or **See the math**, each table with **Show**, and each closes with **Hide**. On **Calculate** a fold stays as you set it while the inputs change; each saved result opens folded.

## The detail under the answer

Under the answer come, in this order: **Filled with defaults**, the inputs that took a default; the math; **Warnings**; the five tables, **Capacity by area** (with the product type, method and rules), **Ramp-up**, **Material per unit**, **Work lines** (with the allowance on every line) and **Counts from the wire list**; then **Settings that differ from the defaults**, marked "this run only" or "the sample's own, this run only" where that applies. The defaults taken, every warning and the settings that differ always show.

Each table's Source column says where a figure came from: counted, table, default, derived, entered, estimated and the like. A line done once per job reads "(once per job)"; a line at the experienced crew's pace, "(experienced crew, 33 %)".

## Warnings

Warnings name the wire list row they come from: no group (grouped by its devices), no route length (counted as 0 ft), a gauge not in the wire master, a terminal code not in the terminal lookup; and, for the whole run, no elevation source, automatic cutting on formboard (its kit-and-cut line stays manual), or shipped estimates in use. Blank template rows are listed as ignored. With the legacy switch on, **Where the legacy rules differ** lists each difference.

## Saved results

**Save** keeps the run with who ran it, when, the settings version and any one-run changes; a saved run is never changed. **Saved results** lists them newest first, the latest 500: the number, **Name**, **Product type**, **Limiting area**, **Hours per unit**, **By** and **When**; on a phone, the number, the name, the limiting area and **Open**. In solo mode a run reads "Run on this computer". With none saved yet, the list says so.

**Open** shows a result as **Calculate** shows it, with its exports, the **Areas** panel and the detail, under a line naming the result, its settings version, who saved it and when. It reads in the page's current language and units. Every role can open and export saved results.

## Exports

After **Save**, and on an opened saved result, **Export result N** sits right under the answer: **PDF report**, **XLSX workbook**, whose math is live formulas on named cells, so a value changed on its Inputs sheet carries through, **CSV**, and **Hand-off file**, the JSON for a capacity plan, which never carries rates or costs.

The PDF, XLSX and CSV read in the page's language and name what the screen names, in its words and number formats; the hand-off file stays in English, for the programs that read it. Lengths follow the **ft / m** switch. Each file is named "result", the result's number and its name. Times print on your clock, with the zone. Rates and costs print only in a PowerUser's or Admin's reports. If an export fails, a note says why.

## What the reports hold

The PDF, XLSX and CSV run in the order a harness area plans: capacity, material, labor, then cost. Where a report shows parts beside a total, such as labor and material beside the cost per unit, the parts are rounded so they add up to the total as shown, so one part can read a hundredth off its own rounding.

## Settings and who may change them

**Settings** names the settings version in use, when it was saved and by whom, then every value the calculator uses, one panel each: its name, its unit, a chip for where the value came from (default, entered, measured, table and the like), an **estimate** chip for a shipped estimate, the value, and its note. **Settings versions**, at the bottom, lists every version. Readers and Creators see the settings read-only, without the labor rates and prices, with the shipped notes and without the versions' notes.

## What the settings hold

The settings are: product types; the method per product type and the area per line; the method tables; labeling and cutting method minutes; engineering per cable foot; the experienced crew's pace and the steps it speeds up; the allowance; hours per person-week and Mexico's legal maximum by year; target efficiency; ramp weeks and ramp curve; wire waste; mounting layout elevations; tie spacing, tie waste and the tie-wrap size split; spare terminals; the import/export declaration, which turns on the declaration step of the point-to-point method; the defaults for a run; the legacy switch, which reproduces older sheets' rules for checking only; the terminal lookup, wire master, tie-wrap parts and consumables; and the labor rate per area.

## Signing in

In team mode the app opens on **Sign in**: type the **Username** and **Password** your Admin gave you. A wrong one reads "The username or password is not right." After five wrong tries in 15 minutes, that username has to wait ("Too many tries. Wait 15 minutes and try again."). An inactive account cannot sign in. **Sign out**, beside the tabs, ends your session; an Admin's change to your role or password, or a deactivation, ends it too.

## Accounts

Only an Admin sees **Accounts**. The app runs in one of two modes. Solo, the default, has no sign-in: the one person using it is Admin. **Switch to team mode** first asks for the first Admin's username and a password of 8 characters or more; **Switch to solo mode** goes back. Team mode has sign-in and four roles: Reader views saved results, Creator also calculates and saves, Power user also changes settings, rates and costs, and Admin also manages accounts.

In team mode each account shows its role, which you can change right there, **Active** or **Inactive** with **Deactivate** or **Activate**, and a box for a new password with **Set password**, which waits for 8 characters or more. **Add account** takes a username (letters, digits, dot, dash or underscore, 64 at most; one already taken is refused), a password of 8 or more and a role. Team mode keeps at least one active Admin: the last one cannot be deactivated or given another role.

## For PowerUser and Admin

This part of the guide shows only to PowerUser and Admin. Everyone else runs with the defaults you set. Under **Settings**, **Edit** opens one setting: its **Value**, written in the form it is shown in, **Note on this setting** and **What changed and why**. **Save as a new version** makes a new settings version with your name, the time and your note; **Cancel** leaves it as it was. A value that cannot be read, or that changes the setting's shape, is refused and nothing is saved.

A run stops until the product type has a method, point-to-point or formboard: when it stops on **Calculate**, **Formboard harness** or **Point-to-point wiring** picks it right there, which saves a settings version; on **This week**, **Open the full planner** takes the job there to pick it.

## Changes for this run only

To try a value for one run only, use **Changes for this run only** on **Calculate**: **Add a change**, pick the **Setting** by name and type its **Value for this run** in the form shown (one that cannot be read stops the answer and is named); the cross beside it removes it. The result marks it "this run only", and the stored settings stay as they were.

## Rates and costs

Rates per area and material prices show only to you, as the cost section: a **Cost** column in **Capacity by area**, **Rate per hour** and **Cost** in **Work lines**, **Price per unit** and **Cost** in **Material per unit**, **Cost** under **One unit takes**, and the cost in your reports. Labor cost per area is (minutes ÷ 60) × (rate per hour); material cost is (quantity) × (price per unit). The seed rates and prices are flat placeholders: replace them with your own.

```example
Wire list: example
Method: formboard
Demand: 4
Plan year: 2027
People per area: 1
Estimated elevations: 2
Expect labor cost per unit: 45.00
Expect material cost per unit: 22.99
Expect cost per unit: 67.98
```

The sample cabinet, at the default settings, takes a little under 17 minutes a wire. If you measured your own work, set the method tables to your times.

```example
Wire list: sample
Method: formboard
Demand: 2
Plan year: 2027
People per area: 1
Expect minutes per unit: 8460.6
Expect formboard area people needed: 4.3
```
