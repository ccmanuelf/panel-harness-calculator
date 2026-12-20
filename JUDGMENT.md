# Judgment log

What reviews changed, newest first. The rules for this file are in `CLAUDE.md` › *Judgment log*.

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
