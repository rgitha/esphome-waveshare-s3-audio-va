"""Build the contents of the release branch.

Adapted from rgitha/esphome-bluetooth-multi-proxy (scripts/build_branch.py).

The release branch carries the firmware package (va.yaml) and every external
component it uses, with one copy per supported ESPHome release range (a
section), and picks the right one when the firmware is compiled:

- voice_assistant and micro_wake_word: ESPHome's components from the section's
  ESPHome release with the section's patch set applied (patches/<name>.patch
  for the set ".", else patches/<set>/<name>.patch).
- esp_audio_stack, esp_afe, adaptive_volume and voip_stack: from the commits of
  the section's fork set in releases.json.
- usb_audio: this repository's own component, one copy for all sections.

A file that is the same in every section is copied as it is. Otherwise:
- C and C++ files hold one block per section, wrapped in a check on
  ESPHOME_VERSION_CODE, so only the matching block compiles.
- Python files run the section's source (kept under _sections/) in their own
  module, so relative imports keep working.
- Other files take the newest section's copy, and the README lists them.
Each sectioned component's __init__.py also refuses an unsupported or
known-broken ESPHome release with a clear message.

    python scripts/build_release.py --source <tree> --state <candidate.json> --out <dir> \\
        [--esphome-dir VERSION=PATH ...] [--version 1.4.0] [--commit SHA]

<tree> is the source the release is built from (the latest release tag). The
state lists the sections ({"start", "source", "patch_set", "fork_set"}) and the
known-broken releases ({version: last good version}).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import versions as mv  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPO = "github://rgitha/esphome-waveshare-s3-audio-va"
PATCHED = ["voice_assistant", "micro_wake_word"]
OWN = ["usb_audio"]
# Fork repo: (URL, components directory, components)
FORKS = {
    "esphome-audio-stack": ("https://github.com/rgitha/esphome-audio-stack", "esphome/components",
                            ["esp_audio_stack", "esp_afe"]),
    "esphome-adaptive-volume": ("https://github.com/rgitha/esphome-adaptive-volume", "components",
                                ["adaptive_volume"]),
    "esphome-voip-stack": ("https://github.com/rgitha/esphome-voip-stack", "esphome/components",
                           ["voip_stack"]),
}
FORK_LICENSE_FILES = ["LICENSE", "THIRD_PARTY_NOTICES.md"]
CPP_SUFFIXES = {".h", ".hpp", ".c", ".cpp", ".tcc"}
STATE_FILE = "release.json"
SECTIONS_DIR = "_sections"


def sectioned_components() -> list[str]:
    return PATCHED + [c for _, _, comps in FORKS.values() for c in comps]


# ---- sources ------------------------------------------------------------------

def fetch_esphome(version: str, cache: Path) -> Path:
    """The esphome package directory of ESPHome <version>, from PyPI."""
    target = cache / version
    if not (target / "esphome").is_dir():
        wheels = cache / f"wheel-{version}"
        wheels.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [sys.executable, "-m", "pip", "download", f"esphome=={version}", "--no-deps",
             "--only-binary=:all:", "-d", str(wheels), "-q"],
            check=True,
        )
        wheel = next(wheels.glob("esphome-*.whl"))
        with zipfile.ZipFile(wheel) as zf:
            members = [n for n in zf.namelist() if n.startswith("esphome/")]
            zf.extractall(target, members)
    return target / "esphome"


def fetch_fork(name: str, commit: str, cache: Path) -> Path:
    """A checkout of fork <name> at <commit>."""
    url = FORKS[name][0]
    target = cache / f"{name}-{commit}"
    if not (target / ".git").is_dir():
        target.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", str(target)], check=True)
        subprocess.run(["git", "-C", str(target), "fetch", "-q", "--depth", "1", url, commit], check=True)
        subprocess.run(["git", "-C", str(target), "-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"],
                       check=True)
    return target


def patch_file(source: Path, patch_set: str, name: str) -> Path:
    base = source / "patches" if patch_set in (".", "") else source / "patches" / patch_set
    return base / f"{name}.patch"


def section_copy(section: dict, source: Path, config: dict, esphome_dirs: dict[str, Path],
                 cache: Path, work: Path) -> Path:
    """Every sectioned component for one section, in work/components."""
    components = work / "components"
    components.mkdir(parents=True)
    ignore = shutil.ignore_patterns("__pycache__")
    esphome = esphome_dirs.get(section["source"]) or fetch_esphome(section["source"], cache)
    for name in PATCHED:
        shutil.copytree(esphome / "components" / name, components / name, ignore=ignore)
        patch = patch_file(source, section["patch_set"], name)
        if not patch.is_file():
            raise SystemExit(f"Patch {patch} doesn't exist")
        subprocess.run(["patch", "-p1", "--forward", "--batch", "--silent", "-d", str(work), "-i", str(patch)],
                       check=True)
    fork_set = config["fork_sets"][section["fork_set"]]
    for fork, (_, path, comps) in FORKS.items():
        if fork not in fork_set:
            raise SystemExit(f"Fork set {section['fork_set']} has no commit for {fork}")
        checkout = fetch_fork(fork, fork_set[fork], cache)
        for comp in comps:
            shutil.copytree(checkout / path / comp, components / comp, ignore=ignore)
            for lic in FORK_LICENSE_FILES:
                if (checkout / lic).is_file():
                    shutil.copy(checkout / lic, components / comp / f"{fork}-{lic}")
    return components


# ---- merging sections -----------------------------------------------------------

def guard(start: str, starts: list[str]) -> str:
    s = mv.code(start)
    e = mv.section_end(start, starts)
    return (f"#if ESPHOME_VERSION_CODE >= VERSION_CODE({s[0]}, {s[1]}, {s[2]}) && "
            f"ESPHOME_VERSION_CODE < VERSION_CODE({e[0]}, {e[1]}, {e[2]})")


CPP_HEADER = """\
// Generated by the voice assistant firmware's release build: one block per
// ESPHome release range. Only the block for the ESPHome version being compiled
// is used.
#include "esphome/core/version.h"
"""

PICK = '''
import re as _va_re

from esphome.const import __version__ as _va_esphome_version

_VA_SECTIONS = {sections!r}  # (start code, source file or None), oldest first
_VA_KNOWN_BROKEN = {known_broken!r}  # release: last good release
_VA_FIRST = {first!r}
_VA_LAST = {last!r}


def _va_code(version):
    m = _va_re.match(r"^(\\d+)\\.(\\d+).(\\d+)-?\\w*$", version)
    return tuple(int(x) for x in m.groups()) if m else None


def _va_pick(version):
    if version in _VA_KNOWN_BROKEN:
        return None, (
            f"ESPHome {{version}} breaks the voice assistant firmware; a fix is being worked on. "
            f"Stay on ESPHome {{_VA_KNOWN_BROKEN[version]}} until it's fixed."
        )
    c = _va_code(version)
    found = None
    for start, src in _VA_SECTIONS:
        if c is not None and start[:2] == c[:2] and start <= c:
            found = (src,)
    if found is None:
        return None, (
            f"The voice assistant firmware supports ESPHome {{_VA_FIRST}} to {{_VA_LAST}}. "
            f"This is ESPHome {{version}}. Support for a new ESPHome release is usually added "
            "within a day; if it hasn't been, check the repository's issues."
        )
    return found[0], None


def _va_run(src):
    from pathlib import Path as _va_Path

    path = _va_Path(__file__).parent / src
    exec(compile(path.read_text(), str(path), "exec"), globals())


_va_src, _va_problem = _va_pick(_va_esphome_version)
'''

INIT_DISPATCHER = '''"""{name} for the voice assistant firmware (generated by the release build).

Runs this component's code for the ESPHome version compiling the firmware, or
refuses an unsupported or known-broken ESPHome release.
"""
''' + PICK + '''
if _va_problem is None:
    _va_run(_va_src)
else:
    import esphome.config_validation as _va_cv

    def CONFIG_SCHEMA(config):  # noqa: N802 - ESPHome's name
        raise _va_cv.Invalid(_va_problem)

    async def to_code(config):
        pass
'''

MODULE_DISPATCHER = '''"""Part of {name} for the voice assistant firmware (generated by the release build).

Runs this module's code for the ESPHome version compiling the firmware.
"""
''' + PICK + '''
if _va_src is not None:
    _va_run(_va_src)
'''


def _files(root: Path) -> set[str]:
    if not root.is_dir():
        return set()
    return {p.relative_to(root).as_posix() for p in root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


def merge(sections: list[dict], copies: dict[str, Path], out: Path, known_broken: dict, first: str,
          last: str) -> list[str]:
    """Writes the sectioned components to out; returns notes on files that differ but can't be sectioned."""
    starts = [s["start"] for s in sections]
    notes = []
    for name in sectioned_components():
        dest = out / name
        dest.mkdir(parents=True)
        per_section = {s["start"]: copies[s["start"]] / name for s in sections}
        rels = sorted(set().union(*(_files(d) for d in per_section.values())))
        package_dirs = {str(Path(r).parent) for r in rels if Path(r).name == "__init__.py"}

        def content(start, rel):
            p = per_section[start] / rel
            return p.read_bytes() if p.is_file() else None

        stored: dict[bytes, str] = {}

        def store(data: bytes, rel: str) -> str:
            if data not in stored:
                digest = hashlib.sha256(data).hexdigest()[:10]
                path = f"{SECTIONS_DIR}/{digest}/{rel}.src"
                (dest / path).parent.mkdir(parents=True, exist_ok=True)
                (dest / path).write_bytes(data)
                stored[data] = path
            # relative to the module's own directory
            depth = len(Path(rel).parts) - 1
            return "/".join([".."] * depth + [stored[data]]) if depth else stored[data]

        for rel in rels:
            datas = {s: content(s, rel) for s in starts}
            present = [s for s in starts if datas[s] is not None]
            same = len(set(datas.values())) == 1 and len(present) == len(starts)
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            suffix = Path(rel).suffix
            table = lambda: [(mv.code(s), store(datas[s], rel) if datas[s] is not None else None)  # noqa: E731
                             for s in starts]
            if rel == "__init__.py":
                target.write_text(INIT_DISPATCHER.format(name=name, sections=table(), known_broken=known_broken,
                                                         first=first, last=last))
            elif same:
                target.write_bytes(datas[starts[0]])
            elif suffix == ".py":
                target.write_text(MODULE_DISPATCHER.format(name=name, sections=table(), known_broken=known_broken,
                                                           first=first, last=last))
            elif suffix in CPP_SUFFIXES and str(Path(rel).parent) in package_dirs:
                parts = [CPP_HEADER]
                for s in present:
                    parts.append(f"{guard(s, starts)}  // section {s}\n")
                    parts.append(datas[s].decode().rstrip("\n") + "\n")
                    parts.append(f"#endif  // section {s}\n")
                target.write_text("".join(parts))
            else:
                target.write_bytes(datas[present[-1]])
                notes.append(f"{name}/{rel}: differs between sections; the copy from section {present[-1]} is used")
    return notes


# ---- the package ---------------------------------------------------------------

EXTERNAL_BLOCK = re.compile(r"(?ms)^external_components:\n.*?(?=^\S)")
FORK_PIN = re.compile(r"github://rgitha/([\w.-]+)@([0-9a-f]{40})")


def package_fork_pins(package: str) -> dict[str, str]:
    block = EXTERNAL_BLOCK.search(package)
    return dict(FORK_PIN.findall(block.group(0))) if block else {}


def check_fork_pins(package: str, config: dict) -> None:
    """The package source's fork commits must match the newest fork set."""
    newest = config["fork_sets"][max(config["fork_sets"], key=mv.code)]
    pins = package_fork_pins(package)
    wrong = {f: (pins.get(f), c) for f, c in newest.items() if pins.get(f) != c}
    if wrong:
        lines = ", ".join(f"{f}: package {p}, releases.json {c}" for f, (p, c) in wrong.items())
        raise SystemExit(f"package/va.yaml and releases.json's newest fork set differ: {lines}")


def build_package(source_text: str, version: str, commit: str, first_start: str, refresh: str) -> str:
    comps = OWN + sectioned_components()
    block = (
        "external_components:\n"
        "  # Built by the release workflow: every component comes from the release branch,\n"
        "  # with the code for the ESPHome version compiling the firmware.\n"
        f"  - source: {REPO}@release\n"
        f"    components: [{', '.join(comps)}]\n"
        f"    refresh: {refresh}\n"
        "\n"
    )
    text, n = EXTERNAL_BLOCK.subn(lambda m: block, source_text)
    if n != 1:
        raise SystemExit("package/va.yaml: expected one external_components block")
    for pattern, value in ((r'(?m)^(  fw_version: )"[^"]*"', f'\\g<1>"{version}"'),
                           (r"(?m)^(  repo_ref: )\S+", f"\\g<1>{commit}"),
                           (r"(?m)^(  min_version: )\S+", f"\\g<1>{first_start}")):
        text, n = re.subn(pattern, value, text, count=1)
        if n != 1:
            raise SystemExit(f"package/va.yaml: no line matches {pattern}")
    return text


# ---- the tree ------------------------------------------------------------------

def build(state: dict, source: Path, out: Path, esphome_dirs: dict[str, Path], version: str, commit: str,
          release_date: str, cache: Path | None = None) -> None:
    config = json.loads((source / "releases.json").read_text())
    sections = sorted(state["sections"], key=lambda s: mv.code(s["start"]))
    if not sections:
        raise SystemExit("No sections to build")
    known_broken = dict(sorted(state.get("known_broken", {}).items(), key=lambda kv: mv.order_key(kv[0])))
    first = mv.month_str(mv.month(sections[0]["start"]))
    last = mv.month_str(mv.month(sections[-1]["start"]))
    package_source = (source / "package" / "va.yaml").read_text()
    check_fork_pins(package_source, config)

    if out.exists():
        for child in out.iterdir():
            if child.name != ".git":
                shutil.rmtree(child) if child.is_dir() else child.unlink()
    out.mkdir(parents=True, exist_ok=True)
    components = out / "components"
    components.mkdir()

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cache = cache or tmp / "cache"
        copies = {s["start"]: section_copy(s, source, config, esphome_dirs, cache, tmp / mv.section_name(s["start"]))
                  for s in sections}
        notes = merge(sections, copies, components, known_broken, first, last)

    ignore = shutil.ignore_patterns("__pycache__")
    for name in OWN:
        shutil.copytree(source / "components" / name, components / name, ignore=ignore)

    package = build_package(package_source, version, commit, sections[0]["start"], "1h")
    header = (f"# Built by the release workflow from version {version} ({commit[:7]}), {release_date}.\n"
              "# Use it from a device's own YAML (examples/esphome-va.yaml on the main branch):\n"
              f"#   packages:\n#     va: {REPO}/va.yaml@release\n")
    (out / "va.yaml").write_text(header + package)
    test = build_package(package_source, version, commit, sections[0]["start"], "always")
    (out / "va_test.yaml").write_text(
        "# Test version: fetches the components from GitHub on every compile\n"
        "# (examples/test/esphome-va-test.yaml on the main branch).\n" + test)
    shutil.copy(source / "LICENSE", out / "LICENSE")

    readme = [
        "# Voice assistant firmware for the Waveshare ESP32-S3-AUDIO-Board: release branch\n",
        f"Version {version} ({commit[:7]}), built {release_date}. Built automatically; see the main branch "
        "for how to use it:\nhttps://github.com/rgitha/esphome-waveshare-s3-audio-va\n",
        (f"Supported ESPHome versions: **{first}** to **{last}**.\n" if first != last
         else f"Supported ESPHome version: **{first}**.\n"),
        "Each ESPHome release range uses components built from one ESPHome release and one set of fork commits:\n",
    ]
    starts = [s["start"] for s in sections]
    for s in sections:
        c = mv.code(s["start"])
        end = mv.section_end(s["start"], starts)
        if c[2] == 0 and end[2] == 0:
            span = f"ESPHome **{mv.month_str(c[:2])}**"
        elif end[2] == 0:
            span = f"ESPHome **{s['start']}** and later {mv.month_str(c[:2])} releases"
        elif end[2] - 1 == c[2]:
            span = f"ESPHome **{s['start']}**"
        else:
            span = f"ESPHome **{s['start']}** to **{end[0]}.{end[1]}.{end[2] - 1}**"
        readme.append(f"- {span}: built from ESPHome **{s['source']}**, fork set **{s['fork_set']}**")
    readme.append("")
    if known_broken:
        readme.append("Known broken ESPHome releases (a fix is being worked on):\n")
        readme += [f"- **{v}**: stay on **{good}**" for v, good in known_broken.items()]
        readme.append("")
    if notes:
        readme.append("Files that differ between ranges but can't be chosen per range (the newest copy is used):\n")
        readme += [f"- {n}" for n in notes]
        readme.append("")
    (out / "README.md").write_text("\n".join(readme) + "\n")
    saved = dict(state)
    saved["sections"] = sections
    saved["known_broken"] = known_broken
    saved["release"] = {"version": version, "commit": commit, "date": release_date}
    (out / STATE_FILE).write_text(json.dumps(saved, indent=2, sort_keys=True) + "\n")
    for n in notes:
        print(f"note: {n}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--esphome-dir", action="append", default=[], metavar="VERSION=PATH")
    parser.add_argument("--version", default="0.0.0", help="the release version, without the v")
    parser.add_argument("--commit", default="0" * 40, help="the commit the release is built from")
    parser.add_argument("--release-date", default=datetime.date.today().isoformat())
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    dirs = {}
    for item in args.esphome_dir:
        v, _, path = item.partition("=")
        dirs[v] = Path(path)
    state = json.loads(args.state.read_text())
    build(state, args.source.resolve(), args.out, dirs, args.version, args.commit, args.release_date, args.cache)
    print("Built the release branch: sections " + ", ".join(s["start"] for s in state["sections"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
