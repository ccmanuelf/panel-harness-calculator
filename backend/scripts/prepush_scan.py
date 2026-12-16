"""The pre-push scan: fails if a word from the owner's private word list appears in what a push would publish.

Usage, from the repository's top:
    PRIVATE_CHECK_DIR=/path/to/private/folder backend/.venv/bin/python backend/scripts/prepush_scan.py \
        [--commits <base>..<head>] [--text <file> ...]

It reads ``private-words.txt`` from PRIVATE_CHECK_DIR (one entry per line; blank lines and lines starting with # are
skipped) and looks for each entry, case-insensitively and as a whole word, in:
- every file git tracks or would add (tracked files plus untracked files .gitignore does not exclude), and its path;
- the branch name, and the messages of the commits in --commits, when given;
- each --text file (for example the pull request text, before it is posted).

It fails when the word list is missing or empty. A finding names the place and the line, never the word it matched.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def load_words() -> list[re.Pattern[str]] | None:
    folder = os.environ.get("PRIVATE_CHECK_DIR")
    path = Path(folder) / "private-words.txt" if folder else None
    if path is None or not path.is_file():
        return None
    words = [w.strip() for w in path.read_text(encoding="utf-8").splitlines()]
    words = [w for w in words if w and not w.startswith("#")]
    return [pattern(w) for w in words]


def pattern(word: str) -> re.Pattern[str]:
    """A whole-word match. A number also stops at a decimal point, so 21.4 is not found inside 121.45 or 21.45."""
    before = r"(?<![\w.])" if word[0].isdigit() else r"(?<!\w)"
    after = r"(?!\w|\.\d)" if word[-1].isdigit() else r"(?!\w)"
    return re.compile(before + re.escape(word) + after, re.IGNORECASE)


def scan_text(place: str, text: str, patterns: list[re.Pattern[str]]) -> list[str]:
    hits = []
    for number, line in enumerate(text.splitlines(), start=1):
        if any(p.search(line) for p in patterns):
            hits.append(f"{place}:{number}")
    return hits


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--commits", help="a git range, such as origin/main..HEAD")
    parser.add_argument("--text", action="append", default=[], help="a file to scan, such as the pull request text")
    args = parser.parse_args()

    patterns = load_words()
    if not patterns:
        print("No private word list (PRIVATE_CHECK_DIR/private-words.txt is missing or empty): the scan cannot run.")
        return 2

    hits: list[str] = []
    files = git("ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")
    for name in filter(None, files):
        hits += [f"file name {name}" for p in patterns if p.search(name)][:1]
        path = Path(name)
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = path.read_bytes().decode("latin-1")
        hits += scan_text(name, text, patterns)

    branch = subprocess.run(["git", "symbolic-ref", "--short", "-q", "HEAD"], capture_output=True, text=True).stdout
    hits += scan_text("branch name", branch, patterns)  # empty on a detached HEAD
    if args.commits:
        for sha in git("rev-list", args.commits).split():
            hits += scan_text(f"commit {sha[:10]} message", git("log", "-1", "--format=%B", sha), patterns)
    for extra in args.text:
        hits += scan_text(extra, Path(extra).read_text(encoding="utf-8"), patterns)

    if hits:
        print(f"Pre-push scan: {len(hits)} line(s) hold a private word. Fix them before pushing:")
        for hit in hits:
            print(f"  {hit}")
        return 1
    print(f"Pre-push scan: clean ({len(files) - 1} files, {len(patterns)} private entries).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
