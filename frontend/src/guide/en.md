# User Guide

This calculator turns a control panel's wire list into work minutes per unit, the units a week each area can build, the people a demand needs, and the wire, terminals and tie wraps per unit. It aims at a very good, realistic estimate from good default values, not an exact figure, and every number shows where it came from.

The calculator is built on published methods, and its results have been checked against a published study. Every default is a starting point: a PowerUser or Admin can change any of them to fit your shop.

## This week

The app opens on **This week**, for every role, asking: "Can my crew build N units this week?" It needs the job's wire list (pasted or a file), the units this week and the people in each shop area (formboard and panel, or panel alone); Engineering keeps its setting. The rest comes from the current settings, as a blank field on **Calculate**, the full planner, and gives the same figures.

The sample comes first (1 unit, 3 people) on its own method, point-to-point, until anything changes; a job of your own takes the method a PowerUser or Admin sets, like this example's formboard.

The answer is the units a week at the limiting area, then the units to spare or short: (units a week at the limit) − (demand). **See how it's figured** shows each step; **Open the full planner** takes this job there. The screen uses the current year; this example, 2027.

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

## Run a wire list

Open **Run**. The first time, it shows a sample: a 500-wire control cabinet shaped like the average cabinet in a published study, with the step-by-step guide on. Press **Start my own** to clear it, or **Load the sample** to see it again.

Only the wire list is needed, marked with a star: paste it, or choose a CSV or XLSX file. Every other field shows its default in grey, and a blank field takes it: the product type, the demand in units a week, the plan year, the people in each area, the estimated elevations and jumpers, and the labeling and cutting methods. The answer, units a week at the limiting area, updates while you type. Nothing is saved until you press **Save**.

Under the answer, the result lists the inputs that took a default, then the math, the areas, every work line, the material and the ramp-up. Warnings name the wire list row they come from; blank template rows are listed as ignored.

## The wire list

One row per wire, or per group of identical wires with a quantity: from device, point and terminal type; to device, point and terminal type; gauge, color, quantity, route length inside and outside the panel, group, and optionally a sub-bundle and a level. A row to JUMPER is a jumper, a row to GND a ground. Route lengths follow the **ft / m** switch at the top; the math runs in feet, because the time standards are per foot.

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

The math and the five full tables under the answer (capacity by area, the ramp-up, material per unit, work lines and counts from the wire list) start folded, so the answer comes first: the math opens with **Show how this was calculated** or **See the math**, each table with **Show**, and each closes with **Hide**. The inputs that took a default, every warning and what this run changed always show.

## Saved results and exports

**Save** keeps the run with who ran it, when, the settings version and any one-run changes; a saved run is never changed. Open it under **Saved results**. Export it as a PDF report, an XLSX workbook whose math is live formulas on named cells, a CSV, or the JSON hand-off file for a capacity plan, which never carries rates or costs. Each report names what the screen names, in its words. Times print on your clock, with the zone.

On **Run** you can name the panel or product the numbers are for, with a short description, one line each. The answer and every report name it, or say the run names none; it never changes a number. The PDF, XLSX and CSV run in the order a harness area plans: capacity, material, labor, then cost. Where a report shows parts beside a total, such as labor and material beside the cost per unit, the parts are rounded so they add up to the total as shown, so one part can read a hundredth off its own rounding.

## Settings and who may change them

**Settings** holds every value the calculator uses: the methods per product type, the method tables, labeling and cutting minutes, allowance, target efficiency, ramp-up, hours per person-week, wire and tie waste, tie spacing and split, spare terminals, the terminal lookup and the consumables. Readers and Creators see the settings without rates and prices, read-only.

## Accounts

The app runs in one of two modes. Solo, the default, has no sign-in: the one person using it is Admin. Team mode has sign-in and four roles: Reader views results, Creator also runs and saves, PowerUser also changes settings, rates and costs, and Admin also manages accounts. The last active Admin cannot be removed.

## For PowerUser and Admin

This part of the guide shows only to PowerUser and Admin. Everyone else runs with the defaults you set. Under **Settings** you change any value; each save makes a new settings version with your name, the time and a short note. A run stops until the product type has a method, point-to-point or formboard: when it stops, you can pick the method right there, which saves a settings version. To try a value for one run only, add it under **Changes for this run only**: the result marks it, and the stored settings stay as they were.

Rates per area and material prices show only to you, as the cost section. Labor cost per area is (minutes ÷ 60) × (rate per hour); material cost is (quantity) × (price per unit). The seed rates and prices are flat placeholders: replace them with your own.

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
