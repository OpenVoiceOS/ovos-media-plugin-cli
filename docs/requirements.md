# System requirements
<!-- agent-hint
covers: the command-line players that the plugin uses, the URI schemes, and what the tests cover
source: ovos_media_plugin_cli/__init__.py:CLIBaseService.player_cmd, ovos_media_plugin_cli/__init__.py:CLIBaseService.supported_uris
generated: no
verify: f=ovos_media_plugin_cli/__init__.py; grep -q 'shutil.which("play")' $f && grep -q 'shutil.which("paplay")' $f && grep -q 'shutil.which("aplay")' $f && grep -q 'shutil.which("mpg123")' $f && grep -q 'shutil.which("afplay")' $f && grep -q "uris = \['file', 'http'\]" $f
see: configuration.md
-->

This page tells you which player the plugin needs on the system, and how the plugin picks one.

## Example

```bash
which play mpg123 paplay aplay
```

The command prints the path of each player that is on the system. When it prints no path, install sox (it supplies `play`) or another player first.

## Steps

1. Install a command-line player. The Python package does not supply one. Real playback needs it. sox `play` plays the most formats.
2. Install the plugin in the same Python environment as ovos-media or ovos-audio.
3. To use a player that the plugin does not find by itself, such as `mpv` or `cvlc`, set `command`. See [Configuration](configuration.md).

## Reference

### How the plugin picks a player

`CLIBaseService.player_cmd` decides the command for each track:

1. The `command` key, else the `play_cmd` key, when one is set.
2. sox `play`, with `--type <ext>`. The plugin takes `<ext>` from the URI: the text after the last `.`, with the query string removed.
3. On macOS, `afplay`.
4. For a track with a `wav` MIME type, `paplay`.
5. Else `mpg123`.
6. Else `aplay`, which plays only WAV files correctly.

The plugin looks for each program with `shutil.which` once, when Python imports the module.

### URI schemes

| Condition | Schemes |
| :--- | :--- |
| sox `play` is on the `PATH` | `file`, `http`, `https` |
| sox `play` is not on the `PATH` | `file`, `http` |

The scheme list depends only on sox, also when `command` names another player.

### Controls

| Control | How |
| :--- | :--- |
| Stop | `SIGTERM`, then `SIGKILL` after 1 second |
| Pause | `SIGSTOP` to the player process |
| Resume | `SIGCONT` to the player process |
| Seek | Not available (`can_seek` is `False`) |
| Volume ducking | Not available: `lower_volume()` and `restore_volume()` do nothing |
| Position | The time since the player started, in milliseconds |
| Length | `-1` while a track plays, because a command-line player reports no duration |

## What the tests cover

Some tests in `test/unittests/` start real subprocesses with `true` or `sleep` as the player. They check the events, the order of tracks and the reported times. The end-to-end tests in `test/test_e2e.py` play a short wav file through a real `ffplay` and a real `OCPMediaPlayer`, and they are skipped when `ffplay` is not installed.

`test/unittests/test_conformance.py` runs the [MediaBackend conformance harness](https://github.com/OpenVoiceOS/ovoscope/blob/dev/docs/media-backend-conformance.md) of ovoscope against `CLIAudioService`, with a fake player process.

---
[Home](index.md) · [Configuration →](configuration.md)
