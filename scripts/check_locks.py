"""Fail when a lockfile no longer matches the files it is compiled from.

The locks are compiled with `uv pip compile` (each lock's header names the command). Tools that edit an input file without recompiling,
Dependabot's pip updater among them, leave a lock that CI installs and tests while the input claims something else. This catches that, offline:

  1. every requirement in a lock's input (following -r) is pinned in that lock, at a version its specifier allows;
  2. every floor in requirements-security-floor.txt holds in every lock that contains the package;
  3. a package pinned in a lock compiled against requirements-dev.lock has the same version there as in requirements-dev.lock.

A lock missing a transitive dependency is already refused by `pip install --require-hashes`. Exit status 1 on any mismatch.
"""

from __future__ import annotations

import pathlib
import re
import sys

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLOORS = "requirements-security-floor.txt"
DEV_LOCK = "requirements-dev.lock"
# lock -> the input it is compiled from; every lock but the dev lock is compiled with `-c requirements-dev.lock`
LOCKS = {
    DEV_LOCK: "requirements-dev.txt",
    "requirements.lock": "requirements.txt",
    "requirements-public.txt": "requirements-public.in",
    "requirements-ci.lock": "requirements-ci.in",
}
# the target the locks are compiled for (--python-version 3.12, linux)
ENV: dict[str, str] = {
    **{k: str(v) for k, v in default_environment().items()},
    "python_version": "3.12",
    "python_full_version": "3.12.0",
    "sys_platform": "linux",
    "platform_system": "Linux",
}
PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?==([^\s;\\]+)")


def requirements(name: str) -> list[Requirement]:
    out: list[Requirement] = []
    for raw in (ROOT / name).read_text(encoding="utf-8").splitlines():
        line = raw.split(" #", 1)[0].strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("-r "):
            out += requirements(line[3:].strip())
            continue
        if line.startswith("-"):
            continue
        req = Requirement(line)
        if req.marker is None or req.marker.evaluate(ENV):
            out.append(req)
    return out


def pins(name: str) -> dict[str, Version]:
    found: dict[str, Version] = {}
    for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
        m = PIN.match(line)
        if m:
            found[canonicalize_name(m.group(1))] = Version(m.group(2))
    return found


def main() -> int:
    problems: list[str] = []
    floors = requirements(FLOORS)
    dev = pins(DEV_LOCK)
    for lock, source in LOCKS.items():
        pinned = pins(lock)
        for req in requirements(source):
            have = pinned.get(canonicalize_name(req.name))
            if have is None:
                problems.append(f"{lock}: {req} (from {source}) is not pinned; recompile it with the command in its header")
            elif not req.specifier.contains(have, prereleases=True):
                problems.append(f"{lock}: pins {req.name}=={have}, but {source} asks for {req}; recompile it with the command in its header")
        for req in floors:
            have = pinned.get(canonicalize_name(req.name))
            if have is not None and not req.specifier.contains(have, prereleases=True):
                problems.append(f"{lock}: pins {req.name}=={have}, outside the floor {req} in {FLOORS}")
        if lock != DEV_LOCK:
            for pkg, have in pinned.items():
                if pkg in dev and dev[pkg] != have:
                    problems.append(f"{lock}: pins {pkg}=={have}, but {DEV_LOCK} pins {dev[pkg]}; the two must agree (compile with -c {DEV_LOCK})")
    for p in problems:
        print(p)
    print(f"locks: {len(LOCKS)} checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
