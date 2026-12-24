"""Tests for the release-branch sync logic (scripts/sync.py, scripts/versions.py).

Adapted from rgitha/esphome-bluetooth-multi-proxy (tests/test_sync.py).
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import versions as mv  # noqa: E402
import sync  # noqa: E402

CONFIG = {"first": "2026.12.0", "window_months": 24, "patch_sets": {"2026.12.0": "2026.12"},
          "fork_sets": {"2026.12.0": {}}}
HASH = "h1"


def ok(*versions):
    return {(v, c): "ok" for v in versions for c in sync.CHIPS}


def fail(*versions):
    return {(v, c): "fail" for v in versions for c in sync.CHIPS}


def run(state, versions, results, config=CONFIG, src_hash=HASH):
    p = sync.plan(config, state, versions, src_hash)
    return p, sync.publish(p, results, state)


def test_version_codes_follow_esphome():
    assert mv.code("2026.12.0b2") == (2026, 12, 0)
    assert mv.order_key("2026.12.0b1") < mv.order_key("2026.12.0b2") < mv.order_key("2026.12.0") < mv.order_key("2026.12.1")
    assert mv.section_for("2026.12.3", ["2026.12.0", "2026.12.2", "2027.1.0"]) == "2026.12.2"
    assert mv.section_for("2026.12.1", ["2026.12.0", "2026.12.2"]) == "2026.12.0"
    assert mv.section_for("2027.2.0", ["2026.12.0", "2027.1.0"]) is None
    assert mv.section_end("2026.12.0", ["2026.12.0", "2026.12.2"]) == (2026, 12, 2)
    assert mv.section_end("2026.12.2", ["2026.12.0", "2026.12.2"]) == (2026, 13, 0)
    assert mv.patch_set_for("2027.3.1", {"2026.12.0": "a", "2027.1.2": "b"}) == "b"


def test_first_run_adds_the_first_month():
    p, out = run(sync.EMPTY_STATE, ["2026.11.2", "2026.12.0b1", "2026.12.0b2"], ok("2026.12.0b1", "2026.12.0b2"))
    assert p["provisional"] == ["2026.12.0"]
    assert p["candidate"]["sections"][0]["source"] == "2026.12.0b2"
    assert {t["version"] for t in p["tests"]} == {"2026.12.0b1", "2026.12.0b2"}  # 2026.11 is before the first
    assert out["publish"] and out["state"]["sections"][0]["start"] == "2026.12.0"
    assert out["state"]["tested"] == {"2026.12.0b1": "ok", "2026.12.0b2": "ok"}


def _state(**extra):
    base = {"sections": [{"start": "2026.12.0", "source": "2026.12.0", "patch_set": "2026.12", "fork_set": "2026.12.0"}],
            "known_broken": {}, "tested": {"2026.12.0": "ok"}, "source_hash": HASH}
    base.update(extra)
    return base


def test_nothing_new_means_nothing_to_do():
    p, out = run(_state(), ["2026.12.0"], {})
    assert p["tests"] == [] and not out["publish"] and out["issues"] == []


def test_new_month_that_builds_is_added():
    p, out = run(_state(), ["2026.12.0", "2027.1.0b1"], ok("2027.1.0b1"))
    assert p["provisional"] == ["2027.1.0"]
    assert [s["start"] for s in out["state"]["sections"]] == ["2026.12.0", "2027.1.0"]
    assert out["publish"] and out["issues"] == []


def test_new_month_that_fails_raises_an_issue_and_is_left_out():
    p, out = run(_state(), ["2026.12.0", "2027.1.0"], fail("2027.1.0"))
    assert [s["start"] for s in out["state"]["sections"]] == ["2026.12.0"]
    assert out["issues"][0]["title"] == "ESPHome 2027.1 needs patch updates"
    assert "2027.1.0" not in out["state"]["tested"]  # retried once the patches are updated
    assert not out["publish"]


def _sources(out):
    return {x["start"]: x["source"] for x in out["state"]["sections"]}


def test_beta_section_moves_up_to_the_final_release():
    state = _state(sections=[{"start": "2026.12.0", "source": "2026.12.0b2", "patch_set": "2026.12", "fork_set": "2026.12.0"}],
                   tested={"2026.12.0b2": "ok"})
    p, out = run(state, ["2026.12.0b2", "2026.12.0"], ok("2026.12.0"))
    assert p["move_ups"] == {"2026.12.0": {"from": "2026.12.0b2", "to": "2026.12.0"}}
    assert p["candidate"]["sections"][0]["source"] == "2026.12.0"
    assert _sources(out) == {"2026.12.0": "2026.12.0"} and out["publish"]


def test_patch_release_that_builds_moves_the_section_up():
    p, out = run(_state(), ["2026.12.0", "2026.12.1"], ok("2026.12.1"))
    assert p["tests"] == [{"version": "2026.12.1", "reason": "move-up"}]
    assert _sources(out) == {"2026.12.0": "2026.12.1"}
    assert out["state"]["tested"]["2026.12.1"] == "ok" and out["publish"]


def test_patch_release_that_fails_keeps_the_source_and_goes_on_the_known_broken_list():
    p, out = run(_state(), ["2026.12.0", "2026.12.1"], fail("2026.12.1"))
    assert _sources(out) == {"2026.12.0": "2026.12.0"}
    assert out["state"]["known_broken"] == {"2026.12.1": "2026.12.0"}
    assert out["issues"][0]["title"] == "ESPHome 2026.12.1 breaks the firmware"
    assert out["publish"]
    # The next day: already tested, no new issue, no move-up.
    p2, out2 = run(out["state"], ["2026.12.0", "2026.12.1"], {})
    assert p2["tests"] == [] and out2["issues"] == []


def test_failed_move_up_leaves_the_other_new_releases_for_the_next_run():
    p, out = run(_state(), ["2026.12.0", "2026.12.1", "2026.12.2"], {**ok("2026.12.1"), **fail("2026.12.2")})
    assert p["move_ups"]["2026.12.0"]["to"] == "2026.12.2"
    assert _sources(out) == {"2026.12.0": "2026.12.0"}
    assert out["state"]["known_broken"] == {"2026.12.2": "2026.12.0"}
    assert "2026.12.1" not in out["state"]["tested"]  # was tested against the failed move-up
    # The next run moves up to 2026.12.1, the newest release left to try.
    p2, out2 = run(out["state"], ["2026.12.0", "2026.12.1", "2026.12.2"], ok("2026.12.1"))
    assert p2["move_ups"]["2026.12.0"]["to"] == "2026.12.1"
    assert _sources(out2) == {"2026.12.0": "2026.12.1"}
    assert out2["state"]["known_broken"] == {"2026.12.2": "2026.12.0"}


def test_mid_month_boundary_sections_move_up_independently():
    config = {**CONFIG, "patch_sets": {"2026.12.0": "2026.12", "2026.12.2": "2026.12.2"}}
    state = _state(sections=[{"start": "2026.12.0", "source": "2026.12.1", "patch_set": "2026.12"},
                             {"start": "2026.12.2", "source": "2026.12.2", "patch_set": "2026.12.2"}],
                   tested={"2026.12.0": "ok", "2026.12.1": "ok", "2026.12.2": "ok"})
    versions = ["2026.12.0", "2026.12.1", "2026.12.2", "2026.12.3"]
    p, out = run(state, versions, ok("2026.12.3"), config=config)
    assert p["move_ups"] == {"2026.12.2": {"from": "2026.12.2", "to": "2026.12.3"}}  # only the later section
    assert _sources(out) == {"2026.12.0": "2026.12.1", "2026.12.2": "2026.12.3"}


def test_change_on_main_rechecks_without_moving_up():
    p, out = run(_state(), ["2026.12.0", "2026.12.1"], ok("2026.12.0"), src_hash="h2")
    assert p["tests"] == [{"version": "2026.12.0", "reason": "recheck"}] and p["move_ups"] == {}
    assert "2026.12.1" not in out["state"]["tested"] and out["publish"]
    p2, out2 = run(out["state"], ["2026.12.0", "2026.12.1"], ok("2026.12.1"), src_hash="h2")
    assert _sources(out2) == {"2026.12.0": "2026.12.1"}  # the next run moves up


def test_known_broken_releases_are_tested_again_after_a_change_on_main():
    state = _state(known_broken={"2026.12.1": "2026.12.0"}, tested={"2026.12.0": "ok", "2026.12.1": "fail"})
    p, out = run(state, ["2026.12.0", "2026.12.1"], ok("2026.12.0"), src_hash="h2")
    assert "2026.12.1" not in out["state"]["tested"] and out["state"]["known_broken"] == {"2026.12.1": "2026.12.0"}
    p2, out2 = run(out["state"], ["2026.12.0", "2026.12.1"], ok("2026.12.1"), src_hash="h2")
    assert out2["state"]["known_broken"] == {} and _sources(out2) == {"2026.12.0": "2026.12.1"}


def test_mid_month_fix_adds_a_section_and_clears_the_known_broken_entry():
    state = _state(known_broken={"2026.12.1": "2026.12.0"}, tested={"2026.12.0": "ok", "2026.12.1": "fail"})
    config = {**CONFIG, "patch_sets": {"2026.12.0": "2026.12", "2026.12.1": "2026.12.1"}}
    p, out = run(state, ["2026.12.0", "2026.12.1"], ok("2026.12.0", "2026.12.1"), config=config, src_hash="h2")
    assert p["main_changed"] and p["provisional"] == ["2026.12.1"]
    assert [s["start"] for s in out["state"]["sections"]] == ["2026.12.0", "2026.12.1"]
    assert out["state"]["sections"][1]["patch_set"] == "2026.12.1"
    assert out["state"]["known_broken"] == {} and out["publish"]


def test_change_on_main_that_breaks_a_section_publishes_nothing():
    p, out = run(_state(), ["2026.12.0"], fail("2026.12.0"), src_hash="h2")
    assert p["tests"] == [{"version": "2026.12.0", "reason": "recheck"}]
    assert not out["publish"] and out["issues"][0]["title"] == "The latest release doesn't build"


def test_months_beyond_24_are_dropped():
    sections = [{"start": f"{2026 + (m // 12)}.{m % 12 + 1}.0", "source": f"{2026 + (m // 12)}.{m % 12 + 1}.0",
                 "patch_set": "2026.12"} for m in range(11, 11 + 24)]  # 2026.12 .. 2028.11
    tested = {s["source"]: "ok" for s in sections}
    state = _state(sections=sections, tested=tested)
    p, out = run(state, list(tested) + ["2028.12.0"], ok("2028.12.0"))
    starts = [s["start"] for s in out["state"]["sections"]]
    assert starts[0] == "2027.1.0" and starts[-1] == "2028.12.0" and len(starts) == 24
    assert "2026.12.0" not in out["state"]["tested"]


def test_fork_set_boundary_adds_a_section():
    config = {**CONFIG, "fork_sets": {"2026.12.0": {"esphome-audio-stack": "a"}, "2026.12.2": {"esphome-audio-stack": "b"}}}
    state = _state(tested={"2026.12.0": "ok", "2026.12.1": "ok"})
    p, out = run(state, ["2026.12.0", "2026.12.1", "2026.12.2"], ok("2026.12.2"), config=config)
    assert p["provisional"] == ["2026.12.2"]
    new = next(s for s in p["candidate"]["sections"] if s["start"] == "2026.12.2")
    assert new["fork_set"] == "2026.12.2" and new["patch_set"] == "2026.12"
    assert out["publish"] and [s["start"] for s in out["state"]["sections"]] == ["2026.12.0", "2026.12.2"]


def test_betas_with_a_final_release_are_not_tested():
    p, _ = run(sync.EMPTY_STATE, ["2026.12.0b1", "2026.12.0b2", "2026.12.0", "2027.1.0b1"], ok("2026.12.0", "2027.1.0b1"))
    tested = {t["version"] for t in p["tests"]}
    assert tested == {"2026.12.0", "2027.1.0b1"}
