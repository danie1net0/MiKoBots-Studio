#!/usr/bin/env python3
"""Fails when a mutant survives in a file this branch changed.

A whole run mutates files the project inherited without tests, where mutants survive by
the hundred, so the gate mutates only the files the branch touched, among those setup.cfg
already lists. A changed test pulls in the file it is named after.

Usage: scripts/check-mutations.py [base]   (base defaults to origin/main)
"""

import configparser
import fnmatch
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
STUDIO = REPOSITORY / "MiKoBots_Studio"
STUDIO_PREFIX = "MiKoBots_Studio/"
SOURCE_PREFIX = "MiKoBots_Studio/src/"
TEST_PREFIX = "MiKoBots_Studio/tests/"
CONFIG_FILE = STUDIO / "setup.cfg"
MUTANTS_DIRECTORY = STUDIO / "mutants"
SURVIVED = ": survived"
TIMEOUT = ": timeout"
NOT_CHECKED = ": not checked"


def git(arguments, check=True):
    return subprocess.run(
        ["git"] + arguments,
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=check,
    )


def require_base(base):
    found = git(["rev-parse", "--verify", f"{base}^{{commit}}"], check=False)

    if found.returncode == 0:
        return

    print(f"a base {base} não existe neste clone, sem ela não há o que comparar")
    sys.exit(2)


def configured_patterns():
    config = configparser.ConfigParser()
    config.read(CONFIG_FILE)
    entries = config["mutmut"]["only_mutate"].split("\n")

    return [entry.strip() for entry in entries if entry.strip()]


def mutated_candidates(patterns):
    """ Every file of src that setup.cfg asks mutmut to mutate. """
    candidates = []

    for path in sorted((STUDIO / "src").rglob("*.py")):
        relative = path.relative_to(STUDIO).as_posix()

        for pattern in patterns:
            if fnmatch.fnmatch(relative, pattern):
                candidates.append(relative)
                break

    return candidates


def merge_base(base):
    """ Where the branch left the base, so only the branch's own work is mutated. """
    return git(["merge-base", base, "HEAD"]).stdout.strip()


def changed_paths(start):
    """ What the branch changed: the working tree and files not added yet included. """
    changed = git(["diff", "--name-only", start]).stdout.split("\n")
    untracked = git(["ls-files", "--others", "--exclude-standard"]).stdout.split("\n")

    return [path for path in changed + untracked if path]


def sources_of_changed_tests(changed, candidates):
    """ A changed test is a reason to mutate the file it is named after. """
    names = {}

    for candidate in candidates:
        names.setdefault(Path(candidate).name, []).append(candidate)

    pulled = []

    for path in changed:
        if not path.startswith(TEST_PREFIX):
            continue

        name = Path(path).name.removeprefix("test_")
        pulled.extend(names.get(name, []))

    return pulled


def files_to_mutate(base):
    candidates = mutated_candidates(configured_patterns())
    changed = changed_paths(merge_base(base))

    selected = []

    for path in changed:
        if not path.startswith(SOURCE_PREFIX):
            continue

        relative = path.replace(STUDIO_PREFIX, "")

        if relative in candidates:
            selected.append(relative)

    selected.extend(sources_of_changed_tests(changed, candidates))

    return sorted(set(selected))


def focused_config(paths):
    original = CONFIG_FILE.read_text()
    config = configparser.ConfigParser()
    config.read_string(original)
    config["mutmut"]["only_mutate"] = "\n" + "\n".join(f"    {path}" for path in paths)

    with open(CONFIG_FILE, "w") as handle:
        config.write(handle)

    return original


def run_mutmut(arguments):
    return subprocess.run(
        [sys.executable, "-m", "mutmut"] + arguments,
        cwd=STUDIO,
        capture_output=True,
        text=True,
    ).stdout


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    require_base(base)

    paths = files_to_mutate(base)

    if not paths:
        print(f"nenhum arquivo mutável mudou desde {base}, nada a mutar")
        return 0

    print("mutando:")

    for path in paths:
        print(f"  {path}")

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    shutil.rmtree(MUTANTS_DIRECTORY, ignore_errors=True)
    original = focused_config(paths)

    try:
        print(run_mutmut(["run"])[-400:])
        results = run_mutmut(["results"])
    finally:
        CONFIG_FILE.write_text(original)

    survivors = [line.strip() for line in results.split("\n") if SURVIVED in line]
    timeouts = [line.strip() for line in results.split("\n") if TIMEOUT in line]
    unchecked = [line.strip() for line in results.split("\n") if NOT_CHECKED in line]

    print()

    if unchecked:
        print(f"a rodada parou antes de testar {len(unchecked)} mutantes; os testes limpos falharam?")
        return 1

    if not survivors and not timeouts:
        print("nenhum mutante sobreviveu no que mudou")
        return 0

    print("mutantes que precisam de asserção:")

    for line in survivors + timeouts:
        print(f"  {line}")

    return 1


if __name__ == "__main__":
    sys.exit(main())
