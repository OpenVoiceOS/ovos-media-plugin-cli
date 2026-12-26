# System requirements
<!-- agent-hint
covers: the command-line players that the plugin uses, the URI schemes, the controls, and what the tests cover
source: ovos_media_plugin_cli/__init__.py:CLIBaseService, ovos_media_plugin_cli/__init__.py:find_mime, test/
generated: no
verify: python3 docs/check_examples.py
see: configuration.md
-->

This page tells you which player the plugin needs on the system, and how the plugin picks one.

## Example

```bash
which play paplay aplay mpg123 afplay
```

The command prints the path of each player that is on the system. When it prints no path, install a player first. sox supplies `play`.

## Steps

1. Install a command-line player. The Python package does not supply one.
2. Install the plugin in the same Python environment as `ovos-media` or `ovos-audio`.
3. To use a player that the plugin does not find by itself, such as `mpv` or `cvlc`, set `command`. See [Configuration](configuration.md).

## Reference

### How the plugin picks a player

The plugin picks the command for each track. It takes the first row that applies.

| Order | Condition | Player |
| :--- | :--- | :--- |
| 1 | `command` or `play_cmd` is set | that command |
| 2 | `play` is found | `play --type <ext>` |
| 3 | The system is macOS and `afplay` is found | `afplay` |
| 4 | The MIME type of the track contains `wav` | `paplay`, else `aplay` |
| 5 | Any other MIME type | `mpg123`, else `aplay` |

`<ext>` is the text of the URI after the last `.`, with the query string removed. `aplay` plays only WAV files correctly. When no row gives a player, the track fails.

For rows 4 and 5, the plugin takes the MIME type from the file name. For a URI that starts with `http`, it first sends an HTTP `HEAD` request and reads the `content-type` header.

The plugin looks for each program with `shutil.which` once, when Python imports the module. Restart the service after you install a player.

### URI schemes

| Condition | Schemes |
| :--- | :--- |
| `play` is found | `file`, `http`, `https` |
| `play` is not found | `file`, `http` |

The scheme list depends only on sox `play`, also when `command` names another player.

### Controls

| Control | How |
| :--- | :--- |
| Stop | `SIGTERM`, then `SIGKILL` after 1 second |
| Pause | `SIGSTOP` to the player process |
| Resume | `SIGCONT` to the player process |
| Seek | Not available (`can_seek` is `False`) |
| Lower and restore volume | Not available |
| Position | The time since the player started, in milliseconds. The paused time counts too. |
| Length | `-1` while a track plays, because the plugin reads no duration from the player |

## What the tests cover

The tests in `test/unittests/test_replaced_track.py` start real subprocesses with `sleep` as the player. The end-to-end tests in `test/test_e2e.py` play a short WAV file through a real `ffplay` and a real `OCPMediaPlayer`. They are skipped when `ffplay` or ovoscope is not installed.

`test/unittests/test_conformance.py` runs the [MediaBackend conformance harness](https://github.com/OpenVoiceOS/ovoscope/blob/dev/docs/media-backend-conformance.md) of ovoscope against `CLIAudioService`, with a fake player process.

---
[Home](index.md) · [Next →](configuration.md)
