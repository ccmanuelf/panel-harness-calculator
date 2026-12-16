# Judgment log

What reviews changed, newest first. The rules for this file are in `CLAUDE.md` › *Judgment log*.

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
