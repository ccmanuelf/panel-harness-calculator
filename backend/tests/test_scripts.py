"""The pre-push scan and the private check, run as the README runs them, on made-up words in a throwaway repo."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script: str, cwd: Path, folder: Path | None, *args: str) -> subprocess.CompletedProcess[str]:
    env = {"PATH": "/usr/bin:/bin", "HOME": str(cwd)}
    if folder is not None:
        env["PRIVATE_CHECK_DIR"] = str(folder)
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], cwd=cwd, env=env, capture_output=True,
                          text=True, check=False)


def repo(tmp_path: Path, files: dict[str, str]) -> Path:
    top = tmp_path / "repo"
    top.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "work"], cwd=top, check=True)
    for name, text in files.items():
        (top / name).write_text(text)
    return top


def words(tmp_path: Path, *entries: str) -> Path:
    folder = tmp_path / "private"
    folder.mkdir()
    (folder / "private-words.txt").write_text("# made-up entries\n" + "\n".join(entries) + "\n")
    return folder


def test_the_scan_finds_a_word_and_names_the_line_not_the_word(tmp_path):
    top = repo(tmp_path, {"a.md": "fine\nmade by Acmeco today\n"})
    out = run("prepush_scan.py", top, words(tmp_path, "acmeco"))
    assert out.returncode == 1 and "a.md:2" in out.stdout and "acmeco" not in out.stdout.lower()


def test_the_scan_finds_a_word_after_a_dot_and_in_a_file_name(tmp_path):
    top = repo(tmp_path, {"b.md": "see www.acmeco.example\n", "acmeco-notes.md": "nothing\n"})
    out = run("prepush_scan.py", top, words(tmp_path, "acmeco"))
    assert out.returncode == 1 and "b.md:1" in out.stdout and "file name" in out.stdout


def test_a_number_matches_whole_and_not_inside_another(tmp_path):
    top = repo(tmp_path, {"c.md": "rate 121.45 and 21.455\n"})
    assert run("prepush_scan.py", top, words(tmp_path, "21.45")).returncode == 0
    (top / "c.md").write_text("rate 21.45 an hour\n")
    assert run("prepush_scan.py", top, tmp_path / "private").returncode == 1


def test_the_scan_refuses_to_pass_without_a_word_list(tmp_path):
    top = repo(tmp_path, {"d.md": "anything\n"})
    assert run("prepush_scan.py", top, None).returncode == 2
    assert run("prepush_scan.py", top, tmp_path).returncode == 2


def test_the_private_check_refuses_to_pass_without_its_folder(tmp_path):
    assert run("private_check.py", tmp_path, None).returncode == 2
    assert run("private_check.py", tmp_path, tmp_path).returncode == 2
