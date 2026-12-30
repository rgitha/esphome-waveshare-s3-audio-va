"""Compile the example YAML against a local release tree, and check the build.

Adapted from rgitha/esphome-bluetooth-multi-proxy (scripts/compile_example.py).

    python scripts/compile_example.py --tree <release tree> --example examples/esphome-va.yaml \\
        --work <dir> [--esphome esphome] [--generate-only]

Points the example's package line at the tree's va.yaml, with the tree's
components as a local external component, and writes throwaway secrets. After
the build it checks:
- the generated project manifest replaces esp-nn everywhere with the commit
  micro_wake_word pins (it adds the override from its Python), and the built sdkconfig
  has CONFIG_NN_PER_TASK_SCRATCH on (full compile only);
- every sdkconfig option the package sets is in the built sdkconfig with that
  value (ESP-IDF ignores an option it no longer knows, with only a warning).
With --generate-only it runs `esphome compile --only-generate` and the first
check alone. Exits non-zero when the build or a check fails.
"""

from __future__ import annotations

import argparse
import base64
import os
from pathlib import Path
import re
import subprocess
import sys

PACKAGE_LINE = re.compile(r"^(\s*va:\s*)github://\S+$", re.M)
SOURCE_LINE = re.compile(r"^(\s*)- source: github://\S+$", re.M)
SDKCONFIG_BLOCK = re.compile(r"(?m)^    sdkconfig_options:\n((?:      .*\n|\s*\n)+)")
SDKCONFIG_OPTION = re.compile(r'^\s+(CONFIG_\w+):\s*"?([^"#\s]+)"?', re.M)
DEVICE = "va-ci"


def prepare(tree: Path, example: Path, work: Path) -> Path:
    work.mkdir(parents=True, exist_ok=True)
    package = (tree / "va.yaml").read_text()
    package, n = SOURCE_LINE.subn(
        lambda m: f"{m.group(1)}- source:\n{m.group(1)}    type: local\n{m.group(1)}    path: {tree / 'components'}",
        package,
    )
    if n != 1:
        raise SystemExit("va.yaml: expected one github external_components source")
    (work / "va_local.yaml").write_text(package)
    text, n = PACKAGE_LINE.subn(r"\1!include va_local.yaml", example.read_text())
    if n != 1:
        raise SystemExit(f"{example}: expected one va package line")
    text = re.sub(r"(?m)^(  device_name: )\S+", rf"\g<1>{DEVICE}", text, count=1)
    target = work / example.name
    target.write_text(text)
    key = base64.b64encode(os.urandom(32)).decode()
    (work / "secrets.yaml").write_text(
        f'api_key_esp32_audio_board: "{key}"\nwifi_ssid: test\nwifi_password: testtest\n')
    return target


def package_sdkconfig(tree: Path) -> dict[str, str]:
    block = SDKCONFIG_BLOCK.search((tree / "va.yaml").read_text())
    if not block:
        raise SystemExit("va.yaml: no sdkconfig_options block")
    return dict(SDKCONFIG_OPTION.findall(block.group(1)))


def check_esp_nn(build: Path) -> list[str]:
    manifest = build / "src" / "idf_component.yml"
    if not manifest.is_file():
        return [f"{manifest} is missing"]
    text = manifest.read_text()
    found = re.search(r"git:\s*\S*github\.com/espressif/esp-nn\S*\s+version:\s*['\"]?([0-9a-f]{40})", text)
    if "overrides:" not in text or not found:
        return ["the project manifest doesn't override esp-nn with an espressif/esp-nn commit"]
    return []


def check_sdkconfig(build: Path, wanted: dict[str, str]) -> list[str]:
    files = list(build.glob("sdkconfig.*"))
    files = [f for f in files if not f.name.endswith((".old", ".esphomeinternal"))] or files
    if not files:
        return [f"no sdkconfig in {build}"]
    built = dict(re.findall(r"(?m)^(CONFIG_\w+)=(.*)$", files[0].read_text()))
    problems = []
    for name, value in wanted.items():
        got = built.get(name, "").strip('"')
        if got != value:
            problems.append(f"{name}: the package sets {value}, the build has {got or 'nothing'}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tree", required=True, type=Path)
    parser.add_argument("--example", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--esphome", default="esphome")
    parser.add_argument("--generate-only", action="store_true")
    args = parser.parse_args()
    tree = args.tree.resolve()
    target = prepare(tree, args.example, args.work)
    cmd = [args.esphome, "compile", str(target)] + (["--only-generate"] if args.generate_only else [])
    code = subprocess.run(cmd).returncode
    if code:
        return code
    build = args.work / ".esphome" / "build" / DEVICE
    problems = check_esp_nn(build)
    if not args.generate_only:
        problems += check_sdkconfig(build, {**package_sdkconfig(tree), "CONFIG_NN_PER_TASK_SCRATCH": "y"})
    for p in problems:
        print(f"check failed: {p}")
    if not problems:
        print("checks passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
