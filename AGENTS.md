# AGENTS.md

## Purpose

A command-line player plugin for OpenVoiceOS. It runs a player such as sox `play`, `mpg123` or a configured command as a subprocess. It supplies an audio backend for `ovos-media` (`opm.media.audio`) and an audio service for the legacy `ovos-audio` (`mycroft.plugin.audioservice`).

## Map

| Path | Content |
| :--- | :--- |
| `ovos_media_plugin_cli/__init__.py` | `CLIBaseService` (the player engine), `CLIAudioService` (`ovos-media` backend) |
| `ovos_media_plugin_cli/audio.py` | Legacy `CLIOldAudioService`, `LEGACY_TYPES` and `load_service` |
| `ovos_media_plugin_cli/version.py` | Version block. The release workflow writes it. |
| `pyproject.toml` | Metadata, dependencies and entry points |
| `test/unittests/` | Unit tests and the ovoscope conformance harness (`test_conformance.py`) |
| `test/test_e2e.py` | End-to-end test with ovoscope and a real `ffplay` |
| `docs/` | User docs, start at `docs/index.md` |
| `docs/check_examples.py` | Compares the tables of the docs with the source |

## Setup, test and lint

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'
SDL_AUDIODRIVER=dummy .venv/bin/pytest test -v   # .github/workflows/build-tests.yml, needs ffmpeg
uvx ruff@0.15.22 check .                         # .github/workflows/lint.yml, informational
python3 docs/check_examples.py                   # docs against the source, no workflow runs it
```

`lint.yml`, `build-tests.yml` and `coverage.yml` call the reusable workflows of `OpenVoiceOS/gh-automations`. The ruff version is the pin of that repository.

## Rules that the tests enforce

- The package declares both entry-point groups, with one legacy entry point, `ovos_cli` (`test_backends.py`, `test_legacy_types.py`).
- `audio.py` has `load_service` and no `autodetect` (`test_legacy_types.py`).
- A playback lifecycle sends nothing on the bus (`test_natural_end.py`, `test_legacy_shim.py`).
- `TRACK_START` comes after the player process starts, and a failed start gives only `ERROR` (`test_track_start.py`).
- `play()` returns before the track ends, and a track that a later `play()` stops reports no end (`test_replaced_track.py`).
- Position and length are `None` with nothing playing, and length is `-1` while a track plays (`test_playback_timestamps.py`).

## Other rules

- Never edit `version.py`.
- `on_track_end` is the one call site of `report_track_end`.
- `stop()` belongs to the base class. Implement `_stop()`.
- A change to a config key, a player choice, an entry point, an accepted type or an event updates the matching table in `docs/`.
