# Playback events
<!-- agent-hint
covers: which PlaybackEvent the ovos-media backend reports, and the cause of each one
source: ovos_media_plugin_cli/__init__.py:CLIBaseService._play_loop, ovos_media_plugin_cli/__init__.py:CLIBaseService.on_track_end
generated: no
verify: python3 docs/check_examples.py
see: legacy-audio.md
-->

This page tells you which `PlaybackEvent` the `ovos-media` backend of this plugin reports, and what causes each one. The legacy service uses other callbacks: see [Legacy ovos-audio](legacy-audio.md).

## Example

A track that plays to its end gives this sequence:

```text
load_track(uri)  -> stores the uri, returns True, reports nothing
play()           -> starts a thread and returns at once
                    the thread starts the player, then reports TRACK_START
                    the player exits with code 0 -> END_OF_MEDIA(uri)
```

A track that `ovos-media` stops gives this sequence:

```text
stop()           -> the thread sends SIGTERM to the player -> STOPPED(uri)
```

## How the plugin reports

The `ovos-media` backend sends no playback state on the message bus. It calls `self.report(...)` or `self.report_track_end(...)` of the `ovos-plugin-manager` base class. `ovos-media` binds a reporter and drives its own state from these calls. The ovos-media page [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md) tells what the daemon does with each event.

Each `play()` call runs the player on its own thread, and that thread watches its own process. A later `play()` takes over: it stops the earlier process, and the earlier thread then reports nothing.

A track can end by itself while a later `play()` starts. Its thread then checks for that `play()`. When the `play()` takes over before the check, the thread reports nothing. When it takes over after the check, the thread reports the end of its own track late, with the URI of that track. The event tells how that track ended: `END_OF_MEDIA`, `ERROR`, or `STOPPED` when the thread stopped its player for a stop request.

## Reference

| Event | When | Code |
| :--- | :--- | :--- |
| `TRACK_START` | After the player process starts. It has no `uri`. A player that does not start gives only `ERROR`. | `on_track_start` |
| `PAUSED` | `pause()` sends `SIGSTOP`. It has no `uri`. | `pause` |
| `RESUMED` | `resume()` sends `SIGCONT`. It has no `uri`. | `resume` |
| `END_OF_MEDIA` | The player exits with code 0, with no stop request. | `on_track_end` |
| `STOPPED` | The track ends after `stop()`. | `on_track_end` |
| `ERROR` | The player exits with a code other than 0. The payload is `player process exited with code <n>`. | `on_track_end` |
| `ERROR` | The player does not start. The payload is `failed to spawn player process`, or the text of the exception. | `on_track_end` |

`END_OF_MEDIA`, `STOPPED` and `ERROR` carry the URI that the thread played, also when a later `load_track` changed the stored URI.

`load_track` reports nothing. It stores the URI and returns `True`. The plugin does not check the URI. `play()` with no stored URI does nothing.

---
[← Prev](configuration.md) · [Home](index.md) · [Next →](legacy-audio.md)
