"""Keep the release branch in step with ESPHome releases (used by the sync workflow).

Adapted from rgitha/esphome-bluetooth-multi-proxy (scripts/sync.py).

    python scripts/sync.py plan --source <tree> --state <release.json> --out <dir> [--pypi | --versions <file>]
    python scripts/sync.py publish --plan <dir>/plan.json --results <dir> --state <release.json> --out <dir>

<tree> is what the release branch is built from: the latest release tag, or
main when a push to main is only tested.

plan: works out what to test, and writes plan.json and candidate.json (the
state to build the tree under test from).
- A new ESPHome month (its first beta or its .0 release) gets a provisional
  section built from its newest release, with the patch set and fork set that
  apply. So does a patch-set or fork-set boundary inside a month.
- New releases in a section's range are tested. A beta is dropped once its
  final release is out. When the newest of them is
  newer than the release the section is built from, the candidate rebuilds the
  section from it (a move-up): every new release in the range is tested
  against that rebuilt section.
- A change in the source (a new tag: package, components, patches, sounds,
  models, releases.json) rechecks each section's own release, with no
  move-ups in that run.

publish: applies the test results, and writes state.json, issues.json and
whether to publish.
- A provisional section that built is kept; one that failed is dropped, with
  an issue.
- A move-up whose release built moves the section to it. One that failed
  keeps the section on its last passing release, puts the release on the
  known-broken list with an issue, and leaves the other new releases of that
  range to be tested again.
- Any other release that fails goes on the known-broken list; one that builds
  comes off it.
- A failed recheck after a source change publishes nothing, with an issue.
  After a source change, known-broken releases are tested again in the next
  run.
- Months older than the support window are dropped.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import versions as mv  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CHIPS = ["va"]  # one example; kept as a list so results stay keyed (version, example)
SOURCE_PATHS = ["package", "components", "patches", "sounds", "models", "releases.json", "LICENSE"]
EMPTY_STATE = {"sections": [], "known_broken": {}, "tested": {}, "source_hash": None}


def source_hash(root: Path = ROOT) -> str:
    """A hash of everything in the source tree that goes into the release branch."""
    h = hashlib.sha256()
    for rel in SOURCE_PATHS:
        path = root / rel
        files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
        for f in files:
            if "__pycache__" in f.parts:
                continue
            h.update(str(f.relative_to(root)).encode())
            h.update(f.read_bytes())
    return h.hexdigest()


def pypi_versions() -> list[str]:
    with urllib.request.urlopen("https://pypi.org/pypi/esphome/json", timeout=60) as resp:
        return list(json.load(resp)["releases"])


def _month_add(m: tuple[int, int], delta: int) -> tuple[int, int]:
    total = m[0] * 12 + (m[1] - 1) + delta
    return (total // 12, total % 12 + 1)


def _ranges(sections: list[dict], releases: list[str]) -> dict[str, list[str]]:
    """The releases each section covers, by section start."""
    starts = [s["start"] for s in sections]
    out = {s: [] for s in starts}
    for v in releases:
        start = mv.section_for(v, starts)
        if start is not None:
            out[start].append(v)
    return out


def _fork_set_for(version: str, config: dict) -> str | None:
    """The start key of the fork set (fork commits) that applies to version."""
    sets = config.get("fork_sets", {})
    return mv.patch_set_for(version, {k: k for k in sets})


def plan(config: dict, state: dict, versions: list[str], src_hash: str) -> dict:
    state = {**EMPTY_STATE, **copy.deepcopy(state)}
    first = mv.code(config["first"])
    releases = sorted(
        (v for v in versions if mv.is_release(v) and mv.code(v) >= first), key=mv.order_key
    )
    # A beta whose final release is out is no longer tested: it has the same
    # version code, so the final release covers it.
    finals = {v for v in releases if mv.order_key(v)[3] == 2}
    releases = [v for v in releases if mv.order_key(v)[3] == 2 or ".".join(map(str, mv.code(v))) not in finals]
    result = {"main_changed": False, "tests": [], "provisional": [], "move_ups": {}, "candidate": None,
              "window_start": None, "source_hash": src_hash}
    if not releases:
        return result
    newest = mv.month(releases[-1])
    window_start = max(_month_add(newest, -(config["window_months"] - 1)), first[:2])
    result["window_start"] = mv.month_str(window_start)
    releases = [v for v in releases if mv.month(v) >= window_start]
    main_changed = state["source_hash"] != src_hash
    result["main_changed"] = main_changed
    tested = state["tested"]

    sections = [dict(s) for s in state["sections"] if mv.month(s["start"]) >= window_start]
    for s in sections:
        s["patch_set"] = mv.patch_set_for(s["start"], config["patch_sets"])
        s["fork_set"] = _fork_set_for(s["start"], config)
    starts = {s["start"] for s in sections}
    provisional = []

    def newest_in(month, at_least=None):
        found = [v for v in releases if mv.month(v) == month and (at_least is None or mv.code(v) >= at_least)]
        return found[-1] if found else None

    for m in sorted({mv.month(v) for v in releases}):
        start = f"{m[0]}.{m[1]}.0"
        if start in starts:
            continue
        src = newest_in(m)
        if tested.get(src) == "fail" and not main_changed:
            continue  # already tried and reported
        provisional.append({"start": start, "source": src, "patch_set": mv.patch_set_for(start, config["patch_sets"]),
                            "fork_set": _fork_set_for(start, config)})
    month_starts = starts | {p["start"] for p in provisional}
    boundaries = {k: None for k in config["patch_sets"]} | {k: None for k in config.get("fork_sets", {})}
    for key in sorted(boundaries, key=mv.code):
        c = mv.code(key)
        if c[2] == 0 or key in starts or f"{c[0]}.{c[1]}.0" not in month_starts or c[:2] < window_start:
            continue
        src = newest_in(c[:2], at_least=c)
        if src is None:
            continue  # the release the fix is for isn't out yet
        if tested.get(src) == "fail" and not main_changed:
            continue
        provisional.append({"start": key, "source": src, "patch_set": mv.patch_set_for(key, config["patch_sets"]),
                            "fork_set": _fork_set_for(key, config)})

    candidate_sections = sorted(sections + provisional, key=lambda s: mv.code(s["start"]))
    provisional_starts = {p["start"] for p in provisional}
    ranges = _ranges(candidate_sections, releases)
    tests: dict[str, str] = {}
    move_ups = {}
    for s in candidate_sections:
        covered = ranges[s["start"]]
        if s["start"] in provisional_starts:
            tests[s["source"]] = "new section"
            for v in covered:
                if v not in tested:
                    tests.setdefault(v, "new release")
            continue
        if main_changed:
            tests[s["source"]] = "recheck"
            continue  # new releases wait for the next run, when they can move the section up
        new = [v for v in covered if v not in tested]
        if not new:
            continue
        top = max(new, key=mv.order_key)
        if mv.order_key(top) > mv.order_key(s["source"]):
            move_ups[s["start"]] = {"from": s["source"], "to": top}
            s["source"] = top
            tests[top] = "move-up"
        for v in new:
            tests.setdefault(v, "new release")

    candidate_broken = {v: good for v, good in state["known_broken"].items()
                        if v not in tests and mv.month(v) >= window_start}
    result.update(
        tests=[{"version": v, "reason": r} for v, r in sorted(tests.items(), key=lambda kv: mv.order_key(kv[0]))],
        provisional=sorted(provisional_starts, key=mv.code),
        move_ups=move_ups,
        candidate={"sections": candidate_sections, "known_broken": candidate_broken},
    )
    return result


def _last_good(version: str, tested: dict[str, str]) -> str | None:
    below = [v for v, r in tested.items() if r == "ok" and mv.order_key(v) < mv.order_key(version)]
    same_month = [v for v in below if mv.month(v) == mv.month(version)]
    pool = same_month or below
    return max(pool, key=mv.order_key) if pool else None


def publish(the_plan: dict, results: dict[tuple[str, str], str], state: dict) -> dict:
    """Returns {"publish": bool, "state": new state, "issues": [{"title", "body"}]}."""
    state = {**EMPTY_STATE, **copy.deepcopy(state)}
    issues = []
    if the_plan["candidate"] is None:
        return {"publish": False, "state": state, "issues": issues}

    def passed(version):
        return all(results.get((version, chip)) == "ok" for chip in CHIPS)

    tests = {t["version"]: t["reason"] for t in the_plan["tests"]}
    failed_rechecks = [v for v, r in tests.items() if r == "recheck" and not passed(v)]
    if failed_rechecks:
        issues.append({
            "title": "The latest release doesn't build",
            "body": "The firmware from the latest release source doesn't compile with ESPHome "
                    + ", ".join(failed_rechecks) + ". The release branch wasn't updated.",
        })
        return {"publish": False, "state": state, "issues": issues}

    sections = [dict(s) for s in the_plan["candidate"]["sections"]]
    skip = set()  # tested this run but not recorded: tested again next run
    for start in the_plan["provisional"]:
        s = next(x for x in sections if x["start"] == start)
        if passed(s["source"]):
            continue
        sections.remove(s)
        c = mv.code(start)
        if c[2] == 0:
            skip |= {v for v in tests if mv.month(v) == c[:2]}
            issues.append({
                "title": f"ESPHome {mv.month_str(c[:2])} needs patch updates",
                "body": f"ESPHome {s['source']} is out, and the patches in patches/{s['patch_set']} don't build "
                        f"with it (or a fork in fork set {s.get('fork_set')} doesn't). Until that's fixed, firmware "
                        f"compiled with ESPHome {mv.month_str(c[:2])} gets the \"not supported\" message.",
            })
        else:
            issues.append({
                "title": f"The fix for ESPHome {start} doesn't build",
                "body": f"patches/{s['patch_set']} with fork set {s.get('fork_set')} doesn't build with "
                        f"ESPHome {s['source']}.",
            })

    ranges = _ranges(the_plan["candidate"]["sections"], list(tests))
    for start, move in the_plan.get("move_ups", {}).items():
        s = next((x for x in sections if x["start"] == start), None)
        if s is None or passed(move["to"]):
            continue
        s["source"] = move["from"]  # stays on its last passing release
        skip |= {v for v in ranges.get(start, []) if v != move["to"]}

    tested = dict(state["tested"])
    known_broken = dict(the_plan["candidate"]["known_broken"])
    kept_sources = {s["source"] for s in sections}
    for v in tests:
        if v in skip:
            continue
        tested[v] = "ok" if passed(v) else "fail"
        if passed(v):
            known_broken.pop(v, None)
            continue
        if v in kept_sources:
            continue  # a dropped provisional section's release (reported above)
        good = _last_good(v, tested) or the_plan["candidate"]["sections"][0]["start"]
        if v not in state["known_broken"]:
            issues.append({
                "title": f"ESPHome {v} breaks the firmware",
                "body": f"The example doesn't compile with ESPHome {v}. It's now on the known-broken list: "
                        f"firmware compiled with it is told to stay on ESPHome {good}. Add a patch set or a "
                        f"fork set starting at {v} to releases.json, then tag a release, to fix it.",
            })
        known_broken[v] = good

    if the_plan["main_changed"]:
        # Test known-broken releases again in the next run, now that the source changed.
        for v in known_broken:
            tested.pop(v, None)

    window = the_plan["window_start"]
    if window:
        w = tuple(int(x) for x in window.split("."))
        sections = [s for s in sections if mv.month(s["start"]) >= w]
        known_broken = {v: g for v, g in known_broken.items() if mv.month(v) >= w}
        tested = {v: r for v, r in tested.items() if mv.month(v) >= w}

    new_state = {
        "sections": sorted(sections, key=lambda s: mv.code(s["start"])),
        "known_broken": dict(sorted(known_broken.items(), key=lambda kv: mv.order_key(kv[0]))),
        "tested": dict(sorted(tested.items(), key=lambda kv: mv.order_key(kv[0]))),
        "source_hash": the_plan["source_hash"],
    }
    changed = any(new_state[k] != state.get(k) for k in ("sections", "known_broken", "source_hash", "tested"))
    # The tested releases are recorded on the release branch too, so they aren't tested again.
    return {"publish": bool(new_state["sections"]) and changed, "state": new_state, "issues": issues}


def _load_state(path: Path | None) -> dict:
    if path and path.is_file():
        return json.loads(path.read_text())
    return dict(EMPTY_STATE)


def _output(github_output: Path | None, **values):
    if github_output:
        with github_output.open("a") as f:
            for k, v in values.items():
                f.write(f"{k}={v}\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--source", type=Path, default=ROOT, help="the tree the release is built from")
    p.add_argument("--config", type=Path, help="default: <source>/releases.json")
    p.add_argument("--state", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--pypi", action="store_true")
    p.add_argument("--versions", type=Path, help="JSON list of versions, instead of PyPI")
    p.add_argument("--github-output", type=Path)
    q = sub.add_parser("publish")
    q.add_argument("--plan", type=Path, required=True)
    q.add_argument("--results", type=Path, required=True, help="dir of <version>__<example>.txt files: success or not")
    q.add_argument("--state", type=Path)
    q.add_argument("--out", type=Path, required=True)
    q.add_argument("--github-output", type=Path)
    args = parser.parse_args()

    if args.cmd == "plan":
        versions = pypi_versions() if args.pypi else json.loads(args.versions.read_text())
        config = json.loads((args.config or args.source / "releases.json").read_text())
        result = plan(config, _load_state(args.state), versions, source_hash(args.source))
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "plan.json").write_text(json.dumps(result, indent=2) + "\n")
        if result["candidate"]:
            (args.out / "candidate.json").write_text(json.dumps(result["candidate"], indent=2) + "\n")
        matrix = [{"version": t["version"], "chip": c} for t in result["tests"] for c in CHIPS]
        has_work = bool(matrix)
        _output(args.github_output, has_work=str(has_work).lower(), matrix=json.dumps({"include": matrix}))
        for t in result["tests"]:
            print(f"test ESPHome {t['version']} ({t['reason']})")
        if not has_work:
            print("Nothing new to test")
        return 0

    the_plan = json.loads(args.plan.read_text())
    results = {}
    for f in args.results.glob("*.txt"):
        version, _, chip = f.stem.partition("__")
        results[(version, chip)] = "ok" if f.read_text().strip() == "success" else "fail"
    outcome = publish(the_plan, results, _load_state(args.state))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "state.json").write_text(json.dumps(outcome["state"], indent=2) + "\n")
    (args.out / "issues.json").write_text(json.dumps(outcome["issues"], indent=2) + "\n")
    _output(args.github_output, publish=str(outcome["publish"]).lower())
    print("publish" if outcome["publish"] else "nothing to publish", f"({len(outcome['issues'])} issues)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
