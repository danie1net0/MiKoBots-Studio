#!/usr/bin/env python3
"""Fails when a line this branch adds to the Studio is not covered, lines and branches.

The project carries a lot of code written before it had tests, so measuring the whole
suite against a single number says nothing. This gate measures only what the branch
changed, and demands all of it.

Usage: scripts/check-changed-coverage.py [base]   (base defaults to origin/main)
"""

import json
import re
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
STUDIO = REPOSITORY / "MiKoBots_Studio"
STUDIO_PREFIX = "MiKoBots_Studio/"
SOURCE_PREFIX = "MiKoBots_Studio/src/"
DEFAULT_BASE = "origin/main"
REPORT_FILE = "coverage-changed.json"
HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def git(arguments):
    return subprocess.run(
        ["git"] + arguments,
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def merge_base(base):
    """ Where the branch left the base, so only the branch's own work is measured. """
    return git(["merge-base", base, "HEAD"]).strip()


def untracked_files():
    """ A file the branch wrote but has not added yet is invisible to git diff. """
    return git(["ls-files", "--others", "--exclude-standard"]).split("\n")


def changed_source_files(start):
    """ Python files of the Studio the branch added or changed, the working tree included. """
    changed = git(["diff", "--name-only", start]).split("\n") + untracked_files()
    sources = []

    for path in changed:
        if not path.startswith(SOURCE_PREFIX):
            continue

        if not path.endswith(".py"):
            continue

        sources.append(path)

    return sorted(set(sources))


def added_lines(start, path):
    """ Line numbers the branch wrote, counted in the file as it is now. """
    if path in untracked_files():
        return list(range(1, len(Path(REPOSITORY / path).read_text().split("\n")) + 1))

    diff = git(["diff", "-U0", start, "--", path])
    lines = []
    line_number = 0

    for line in diff.split("\n"):
        header = HUNK_HEADER.match(line)

        if header:
            line_number = int(header.group(1))
            continue

        if not line.startswith("+"):
            continue

        if line.startswith("+++"):
            continue

        lines.append(line_number)
        line_number += 1

    return lines


def measure_coverage():
    sys.stdout.flush()

    subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests/",
            "-q",
            "--cov=src",
            "--cov-branch",
            f"--cov-report=json:{REPORT_FILE}",
            "--cov-report=",
        ],
        cwd=STUDIO,
        check=True,
    )

    return json.loads((STUDIO / REPORT_FILE).read_text())


def uncovered(file_coverage, written_lines):
    """ Statements the tests never ran, and branches they only took one way. """
    missing_lines = set(file_coverage["missing_lines"])
    written = set(written_lines)

    lines = sorted(missing_lines & written)
    branches = sorted(
        {branch[0] for branch in file_coverage["missing_branches"] if branch[0] in written}
    )

    return lines, branches


def report(path, lines, branches):
    print(f"  {path}")

    if lines:
        print(f"    linhas sem cobertura: {lines}")

    if branches:
        print(f"    branches tomados só de um lado: {branches}")


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_BASE
    start = merge_base(base)
    sources = changed_source_files(start)

    if not sources:
        print(f"nenhum arquivo de src mudou desde {base}, nada a cobrar")
        return 0

    print(f"arquivos mudados desde {base}:")

    for path in sources:
        print(f"  {path}")

    coverage = measure_coverage()
    failures = []

    for path in sources:
        measured = path.replace(STUDIO_PREFIX, "")
        file_coverage = coverage["files"].get(measured)

        if file_coverage is None:
            failures.append((path, [], []))
            print(f"  {path}: a cobertura não mediu este arquivo")
            continue

        lines, branches = uncovered(file_coverage, added_lines(start, path))

        if lines or branches:
            failures.append((path, lines, branches))

    print()

    if not failures:
        print("cobertura do que mudou: 100% das linhas e dos branches")
        return 0

    print("cobertura incompleta no que mudou:")

    for path, lines, branches in failures:
        report(path, lines, branches)

    return 1


if __name__ == "__main__":
    sys.exit(main())
