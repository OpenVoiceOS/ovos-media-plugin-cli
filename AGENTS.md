# AGENTS.md

## Purpose

Command-line player plugin. It runs a player such as sox `play`, `mpg123` or a configured command as a subprocess. It supplies an audio backend for ovos-media (MediaBackend v2, `opm.media.audio`) and an audio service for the legacy ovos-audio (`mycroft.plugin.audioservice`).

## Map

| Path | Content |
| :--- | :--- |
| `ovos_media_plugin_cli/__init__.py` | `CLIBaseService` (the player engine), `CLIAudioService` (ovos-media backend) |
| `ovos_media_plugin_cli/audio.py` | Legacy `CLIOldAudioService` and `load_service` |
| `ovos_media_plugin_cli/version.py` | Version block. The release automation writes it. |
| `pyproject.toml` | Metadata and entry points |
| `test/unittests/` | Unit tests. Some start `true` or `sleep` as the player. |
| `test/test_e2e.py` | End-to-end test with ovoscope and a real `ffplay` |
| `test/unittests/test_conformance.py` | ovoscope MediaBackend conformance harness |
| `docs/` | User docs, start at `docs/index.md` |

## Setup and test

```bash
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'
.venv/bin/pytest test/
```

## Rules

- Never edit `version.py`.
- The ovos-media backend reports playback only through `self.report` and `self.report_track_end`. It sends no playback state on the bus.
- `on_track_end` is the one call site of `report_track_end`.
- `stop()` belongs to the base class. Implement `_stop()`.
- Docs follow `docs/index.md`. A change to a config key or an event updates `docs/configuration.md` or `docs/events.md` in the same PR.
