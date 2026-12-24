"""ESPHome version handling shared by the build and sync scripts.

Adapted from rgitha/esphome-bluetooth-multi-proxy (scripts/mpversions.py).

A version's code is (year, month, patch), parsed the way ESPHome writes
ESPHOME_VERSION_CODE into version.h: a beta such as 2026.12.0b2 has the code of
2026.12.0. A section of the release branch covers the versions of one month
from its start up to the next section's start in that month.
"""

from __future__ import annotations

import re

_CODE = re.compile(r"^(\d+)\.(\d+).(\d+)-?\w*$")  # as esphome/writer.py generate_version_h
_ORDER = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:(b|rc)(\d+))?$")


def code(version: str) -> tuple[int, int, int] | None:
    """(year, month, patch) as ESPHome's C++ sees it, or None if unparsable."""
    m = _CODE.match(version)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def month(version: str) -> tuple[int, int] | None:
    c = code(version)
    return c[:2] if c else None


def order_key(version: str) -> tuple:
    """Release order: 2026.12.0b1 < 2026.12.0b2 < 2026.12.0 < 2026.12.1."""
    m = _ORDER.match(version)
    if not m:
        return (0, 0, 0, 0, 0)
    y, mo, p, pre, n = m.groups()
    rank = {"b": 0, "rc": 1}.get(pre, 2)
    return (int(y), int(mo), int(p), rank, int(n or 0))


def is_release(version: str) -> bool:
    """A final release or a beta/rc (not dev or other suffixes)."""
    return _ORDER.match(version) is not None


def month_str(m: tuple[int, int]) -> str:
    return f"{m[0]}.{m[1]}"


def months_between(a: tuple[int, int], b: tuple[int, int]) -> int:
    """How many months b is after a."""
    return (b[0] - a[0]) * 12 + (b[1] - a[1])


def section_for(version: str, starts: list[str]) -> str | None:
    """The start of the section covering version: the greatest start in the
    same month at or below the version's code. None if the month has none."""
    c = code(version)
    if c is None:
        return None
    best = None
    for start in starts:
        s = code(start)
        if s and s[:2] == c[:2] and s <= c and (best is None or s > code(best)):
            best = start
    return best


def section_end(start: str, starts: list[str]) -> tuple[int, int, int]:
    """Exclusive end code of a section: the next start in its month, else
    the next month (written as month + 1, which compares correctly)."""
    s = code(start)
    later = sorted(code(x) for x in starts if code(x)[:2] == s[:2] and code(x) > s)
    return later[0] if later else (s[0], s[1] + 1, 0)


def patch_set_for(version: str, patch_sets: dict[str, str]) -> str | None:
    """The patch set with the greatest start version at or below version."""
    c = code(version)
    best = None
    for start, name in patch_sets.items():
        s = code(start)
        if s and s <= c and (best is None or s > best[0]):
            best = (s, name)
    return best[1] if best else None


def section_name(start: str) -> str:
    y, m, p = code(start)
    return f"_s{y}_{m:02d}_{p}"
