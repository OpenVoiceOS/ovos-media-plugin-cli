# Playback events
<!-- agent-hint
covers: which PlaybackEvent the cli backend reports, and the cause of each one
source: ovos_media_plugin_cli/__init__.py:CLIBaseService._play_loop, ovos_media_plugin_cli/__init__.py:CLIBaseService.on_track_end
generated: no
verify: f=ovos_media_plugin_cli/__init__.py; grep -q 'self.report(PlaybackEvent.TRACK_START)' $f && grep -q 'self.report(PlaybackEvent.PAUSED)' $f && grep -q 'self.report(PlaybackEvent.RESUMED)' $f && grep -q 'error = f"player process exited with code {returncode}"' $f && grep -q 'error = "failed to spawn player process"' $f
see: legacy-audio.md
-->

This page tells you which `PlaybackEvent` the ovos-media backend of this plugin reports, and what causes each one. The legacy `ovos_cli` service uses other callbacks; see [Legacy ovos-audio](legacy-audio.md).

## Example

A track that plays to its end gives this sequence:

```text
load_track(uri)  -> stores the uri, returns True, reports nothing
play()           -> starts a thread and returns at once
                    the thread starts the player, then reports TRACK_START
                    the player exits with code 0 -> END_OF_MEDIA(uri)
```

A track that ovos-media stops gives this sequence:

```text
stop()           -> the thread sends SIGTERM to the player -> STOPPED(uri)
```

## How the plugin reports

The plugin never sends playback state on the message bus. It calls `self.report(...)` or `self.report_track_end(...)` from `ovos-plugin-manager`. ovos-media binds a reporter and drives its own state machine from these calls. The ovos-media page [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md) tells what the daemon does with each event.

Each `play()` call runs the player on its own thread and watches its own process. A later `play()` takes over: it stops the earlier process, and the earlier thread then reports nothing. A loop in its stop path terminates only the player process that it started.

A track can end by itself while a later `play()` starts. Its thread then reports the end of its own track late, and a `stop()` for the later track does not change that report: the thread reports `END_OF_MEDIA` for a player that exited with code 0, and `STOPPED` only when the thread stopped the player for a stop request.

## Reference

| Event | When | Code |
| :--- | :--- | :--- |
| `TRACK_START` | After the player process starts. A player that does not start gives only `ERROR`. It has no `uri`. | `on_track_start` |
| `PAUSED` | `pause()` sends `SIGSTOP`. It has no `uri`. | `pause` |
| `RESUMED` | `resume()` sends `SIGCONT`. It has no `uri`. | `resume` |
| `END_OF_MEDIA` | The player exits with code 0, with no stop request | `on_track_end` |
| `STOPPED` | The track ends after `stop()` | `on_track_end` |
| `ERROR` | The player exits with a code other than 0. Payload: `player process exited with code <n>` | `_play_loop` |
| `ERROR` | The player does not start. Payload: `failed to spawn player process`, or the text of the exception | `_play_loop` |

`END_OF_MEDIA`, `STOPPED` and `ERROR` carry the URI that the thread played, also when a later `load_track` changed the stored URI.

`load_track` reports nothing. It stores the URI and returns `True`. The plugin does not check the URI before `play()`.

---
[← Configuration](configuration.md) · [Home](index.md) · [Legacy ovos-audio →](legacy-audio.md)
