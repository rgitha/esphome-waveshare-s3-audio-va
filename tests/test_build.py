"""Tests for the release tree build (scripts/build_release.py).

Adapted from rgitha/esphome-bluetooth-multi-proxy (tests/test_build.py).
"""

import importlib
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_release  # noqa: E402

SECTIONS = [
    {"start": "2026.12.0", "source": "2026.12.2", "patch_set": ".", "fork_set": "2026.12.0"},
    {"start": "2027.1.0", "source": "2027.1.0", "patch_set": ".", "fork_set": "2027.1.0"},
]


def _copy(root: Path, tag: str, same: bool = False) -> Path:
    d = root / "components" / "micro_wake_word"
    (d / "sub").mkdir(parents=True)
    (d / "__init__.py").write_text(f"TAG = {tag!r}\nfrom . import helper\nHELPER = helper.VALUE\n")
    (d / "helper.py").write_text(f"VALUE = {tag + '-helper'!r}\n")
    (d / "sub" / "__init__.py").write_text("")
    (d / "sub" / "platform.py").write_text(f"WHO = {tag!r}\n")
    (d / "micro_wake_word.cpp").write_text(f"// {tag}\n")
    (d / "same.h").write_text("// the same everywhere\n")
    (d / "notes.txt").write_text(f"{tag}\n")
    if not same:
        (d / "only_new.h").write_text(f"// only {tag}\n") if tag == "b" else None
    return root / "components"


def _merge(tmp_path, known_broken=None):
    copies = {"2026.12.0": _copy(tmp_path / "a", "a"), "2027.1.0": _copy(tmp_path / "b", "b")}
    out = tmp_path / "out" / "components"
    out.mkdir(parents=True)
    notes = build_release.merge(SECTIONS, copies, out, known_broken or {}, "2026.12", "2027.1")
    return out / "micro_wake_word", notes


def test_merge_sections_cpp_and_keeps_identical_files(tmp_path):
    d, notes = _merge(tmp_path)
    cpp = (d / "micro_wake_word.cpp").read_text()
    assert cpp.startswith(build_release.CPP_HEADER)
    assert "VERSION_CODE(2026, 12, 0) && ESPHOME_VERSION_CODE < VERSION_CODE(2026, 13, 0)" in cpp
    assert "VERSION_CODE(2027, 1, 0) && ESPHOME_VERSION_CODE < VERSION_CODE(2027, 2, 0)" in cpp
    assert cpp.count("#endif  // section") == 2
    assert (d / "same.h").read_text() == "// the same everywhere\n"
    only_new = (d / "only_new.h").read_text()
    assert only_new.count("#endif  // section") == 1 and "2027, 1, 0" in only_new
    assert (d / "notes.txt").read_text() == "b\n"
    assert notes == ["micro_wake_word/notes.txt: differs between sections; the copy from section 2027.1.0 is used"]
    for py in ("__init__.py", "helper.py", "sub/platform.py"):
        compile((d / py).read_text(), py, "exec")  # valid Python


def _import(out_parent: Path, name: str):
    sys.path.insert(0, str(out_parent))
    try:
        for mod in [m for m in sys.modules if m == name or m.startswith(name + ".")]:
            del sys.modules[mod]
        return importlib.import_module(name)
    finally:
        sys.path.remove(str(out_parent))


def test_dispatcher_runs_the_section_for_the_running_esphome(tmp_path):
    pytest.importorskip("esphome.const")
    from esphome.const import __version__

    d, _ = _merge(tmp_path)
    mod = _import(d.parent, "micro_wake_word")
    expected = "b" if build_release.mv.code(__version__) >= (2027, 1, 0) else "a"
    if build_release.mv.code(__version__)[:2] not in ((2026, 12), (2027, 1)):
        pytest.skip(f"ESPHome {__version__} is outside the test sections")
    assert mod.TAG == expected and mod.HELPER == expected + "-helper"
    platform = importlib.import_module("micro_wake_word.sub.platform")
    assert platform.WHO == expected


def test_dispatcher_refuses_a_known_broken_release(tmp_path):
    pytest.importorskip("esphome.const")
    import esphome.config_validation as cv
    from esphome.const import __version__

    d, _ = _merge(tmp_path, known_broken={__version__: "2026.12.0"})
    mod = _import(d.parent, "micro_wake_word")
    with pytest.raises(cv.Invalid, match="breaks the voice assistant firmware"):
        mod.CONFIG_SCHEMA({})


PACKAGE = """\
substitutions:
  fw_version: "1.3.0"
  repo_ref: main

esphome:
  min_version: 2026.12.0 # note

external_components:
  - source: github://rgitha/esphome-audio-stack@{a}
    components: [esp_audio_stack, esp_afe]
  - source: github://rgitha/esphome-adaptive-volume@{b}
    components: [adaptive_volume]
  - source: github://rgitha/esphome-waveshare-s3-audio-va@${{repo_ref}}
    components: [voice_assistant, micro_wake_word, usb_audio]
  - source: github://rgitha/esphome-voip-stack@{c}
    components: [voip_stack]

esp_audio_stack:
"""


def test_package_points_every_component_at_the_release_branch():
    pins = {"a": "1" * 40, "b": "2" * 40, "c": "3" * 40}
    text = build_release.build_package(PACKAGE.format(**pins), "1.4.0", "f" * 40, "2026.12.0", "1h")
    assert text.count("- source:") == 1
    assert "github://rgitha/esphome-waveshare-s3-audio-va@release" in text and "refresh: 1h" in text
    for comp in ("usb_audio", "voice_assistant", "micro_wake_word", "esp_audio_stack", "esp_afe",
                 "adaptive_volume", "voip_stack"):
        assert comp in text
    assert 'fw_version: "1.4.0"' in text and f"repo_ref: {'f' * 40}" in text
    assert "\nesp_audio_stack:\n" in text


def test_fork_pins_must_match_the_newest_fork_set():
    pins = {"a": "1" * 40, "b": "2" * 40, "c": "3" * 40}
    package = PACKAGE.format(**pins)
    config = {"fork_sets": {"2026.12.0": {"esphome-audio-stack": "0" * 40},
                            "2027.1.0": {"esphome-audio-stack": "1" * 40, "esphome-adaptive-volume": "2" * 40,
                                         "esphome-voip-stack": "3" * 40}}}
    build_release.check_fork_pins(package, config)
    config["fork_sets"]["2027.1.0"]["esphome-voip-stack"] = "4" * 40
    with pytest.raises(SystemExit, match="esphome-voip-stack"):
        build_release.check_fork_pins(package, config)


def test_repo_package_matches_releases_json():
    package = (ROOT / "package" / "va.yaml").read_text()
    build_release.check_fork_pins(package, json.loads((ROOT / "releases.json").read_text()))
