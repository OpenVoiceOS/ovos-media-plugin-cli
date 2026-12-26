#!/usr/bin/env python3
"""Compare the tables and config blocks of the docs with the source.

Standard library only. It parses the source and never imports the package.
Exits 1 on a difference.
"""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
PAGES = [ROOT / "README.md", *sorted(DOCS.glob("*.md"))]

PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
ENGINE = ast.parse((ROOT / "ovos_media_plugin_cli/__init__.py").read_text())
LEGACY = ast.parse((ROOT / "ovos_media_plugin_cli/audio.py").read_text())

failures = []


def same(label, docs, source):
    if docs == source:
        print(f"ok    {label}: {source}")
    else:
        failures.append(label)
        print(f"FAIL  {label}\n      docs:   {docs}\n      source: {source}")


def table(page, *header):
    """Rows of the table of *page* whose first header cells are *header*."""
    lines = (ROOT / page).read_text().splitlines()
    for i, line in enumerate(lines):
        if cells(line)[:len(header)] == list(header):
            rows = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                rows.append(cells(row))
            return rows
    raise SystemExit(f"FAIL  {page}: no table with the header {header}")


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []


def names(text):
    return re.findall(r"`([^`]+)`", text)


def method(name):
    return next(n for n in ast.walk(ENGINE) if isinstance(n, ast.FunctionDef) and n.name == name)


def strings(node):
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


# config keys
keys = {n.args[0].value: ast.unparse(n.args[1]) if len(n.args) > 1 else "none"
        for tree in (ENGINE, LEGACY) for n in ast.walk(tree)
        if isinstance(n, ast.Call) and ast.unparse(n.func) == "self.config.get"}
for page in ("README.md", "docs/configuration.md"):
    rows = table(page, "Key", "Default")
    same(f"{page} config keys", [(names(r[0])[0], r[1]) for r in rows], list(keys.items()))

# entry points
groups = PROJECT["entry-points"]
same("docs/configuration.md entry points",
     sorted(tuple(names(c)[0] for c in r[:3]) for r in table("docs/configuration.md", "Group", "Name")),
     sorted((g, n, v) for g, eps in groups.items() for n, v in eps.items()))

# legacy types and the default of "active"
legacy_types = next(ast.literal_eval(n.value) for n in LEGACY.body
                    if isinstance(n, ast.Assign) and n.targets[0].id == "LEGACY_TYPES")
rows = dict(table("docs/legacy-audio.md", "Item", "Value"))
same("docs/legacy-audio.md accepted types", names(rows["Accepted `type` values"]), list(legacy_types))
active = next(n.args[1].value for n in ast.walk(LEGACY)
              if isinstance(n, ast.Call) and n.args and isinstance(n.args[0], ast.Constant)
              and n.args[0].value == "active")
same("docs/legacy-audio.md active default", names(rows["`active` default"]), [json.dumps(active)])

# programs that the plugin looks for
programs = [n.args[0].value for n in ast.walk(ENGINE)
            if isinstance(n, ast.Call) and ast.unparse(n.func) == "shutil.which"]
example = re.search(r"^which (.+)$", (DOCS / "requirements.md").read_text(), re.M).group(1)
same("docs/requirements.md which example", sorted(example.split()), sorted(programs))
rows = table("docs/requirements.md", "Order", "Condition", "Player")
same("docs/requirements.md player order", [names(r[2]) for r in rows[1:]],
     [["play --type <ext>"], ["afplay"], ["paplay", "aplay"], ["mpg123", "aplay"]])
same("player_cmd branch order",
     re.findall(r"self\.(sox_play|afplay|pulse_play|mpg123_play|alsa_play)\b",
                ast.unparse(method("player_cmd"))),
     ["sox_play", "sox_play", "afplay", "afplay", "pulse_play", "mpg123_play",
      "mpg123_play", "alsa_play"])

# URI schemes
base = next(ast.literal_eval(n.value) for n in ast.walk(method("supported_uris"))
            if isinstance(n, ast.Assign))
extra = [n.args[0].value for n in ast.walk(method("supported_uris"))
         if isinstance(n, ast.Call) and ast.unparse(n.func) == "uris.append"]
same("docs/requirements.md URI schemes",
     [names(r[1]) for r in table("docs/requirements.md", "Condition", "Schemes")],
     [base + extra, base])

# playback events and error payloads
reported = {n.attr for n in ast.walk(ENGINE)
            if isinstance(n, ast.Attribute) and ast.unparse(n.value) == "PlaybackEvent"}
rows = table("docs/events.md", "Event", "When")
same("docs/events.md events", sorted({names(r[0])[0] for r in rows}), sorted(reported))
payloads = [s.strip() for s in strings(method("_play_loop"))
            if s.startswith(("player process", "failed to spawn"))]
documented = " ".join(r[1] for r in rows)
same("docs/events.md error payloads", [p for p in payloads if p in documented], payloads)

# every JSON block parses and names only real entry points, types and keys
modules = list(groups["opm.media.audio"])
entries = 0
for page in PAGES:
    for block in re.findall(r"```json\n(.*?)```", page.read_text(), re.S):
        config = json.loads(block)
        for entry in config.get("media", {}).get("audio_players", {}).values():
            entries += 1
            unknown = set(entry) - {"module", "aliases", "active", *keys}
            if entry["module"] not in modules or unknown:
                same(f"{page.name} audio_players entry", entry, {"module": modules})
        for name, entry in config.get("Audio", {}).get("backends", {}).items():
            if name == "OCP":  # the entry of the OCP plugin, not of this one
                continue
            entries += 1
            unknown = set(entry) - {"type", "active", *keys}
            if entry["type"] not in legacy_types or unknown:
                same(f"{page.name} Audio.backends entry", entry, {"type": legacy_types})
print(f"ok    JSON blocks: {entries} backend entries checked")

# install lines name this package
packages = {p for page in PAGES for line in page.read_text().splitlines()
            if line.startswith("uv pip install") for p in line.split()
            if p.startswith("ovos-media-plugin")}
same("install lines", sorted(packages), [PROJECT["name"]])

# the index lists each page
index = (DOCS / "index.md").read_text()
same("docs/index.md pages", sorted(set(re.findall(r"\]\(([a-z0-9-]+\.md)\)", index))),
     sorted(p.name for p in DOCS.glob("*.md") if p.name != "index.md"))

print(f"{len(PAGES)} pages, {len(failures)} differences")
sys.exit(1 if failures else 0)
