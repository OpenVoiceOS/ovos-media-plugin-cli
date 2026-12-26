# Legacy ovos-audio
<!-- agent-hint
covers: the mycroft.plugin.audioservice entry point, its config and how it reports playback to ovos-audio
source: pyproject.toml, ovos_media_plugin_cli/audio.py, ovos-audio ovos_audio/audio.py
generated: no
verify: python3 docs/check_examples.py
see: limits.md
-->

This page tells you how to use the plugin with the legacy `ovos-audio` service instead of `ovos-media`.

## Example

```bash
uv pip install --prerelease=allow ovos-audio ovos-media-plugin-cli
```

```json
{
  "Audio": {
    "default-backend": "cli",
    "backends": {
      "OCP": {"preferred_audio_services": ["cli"]},
      "cli": {"type": "cli", "active": true, "command": "mpv --no-terminal"}
    }
  }
}
```

The plugin needs `ovos-plugin-manager>=3.2.4a1,<4.0.0`. `ovos-audio` 1.2.0 needs a version below 3.0, so use a prerelease of `ovos-audio`.

## Steps

1. Install the plugin in the environment of `ovos-audio`.
2. Add a backend entry with `"type": "cli"` under `Audio.backends`.
3. Set `default-backend` to the name of the entry. The default value in `mycroft.conf` is `mpv`.
4. For the media that OCP plays, put the name of the entry first in `Audio.backends.OCP.preferred_audio_services`.
5. Restart `ovos-audio`.

OCP keeps a stored copy of that list. The manual section [Select a backend](https://openvoiceos.github.io/beta-technical-manual/media-plugins/#select-a-backend) tells how to change the stored order.

For each play request, `ovos-audio` reads the scheme of the first URI and takes the first of these backends that supports it:

1. The backend whose name is in the utterance of the request.
2. The `default-backend`.
3. Each other backend.

The default `mycroft.conf` has a `simple` entry of type `ovos_audio_simple`. This plugin serves that entry with no config, and finds a player by itself.

## Reference

| Item | Value |
| :--- | :--- |
| Entry-point group | `mycroft.plugin.audioservice` |
| Entry-point name | `ovos_cli`, which points to the module `ovos_media_plugin_cli.audio` |
| Loader | `load_service(base_config, bus)` makes one `CLIOldAudioService` for each active entry with an accepted `type` |
| Accepted `type` values | `cli`, `ovos_cli`, `simple`, `ovos_simple`, `ovos_audio_simple` |
| `active` default | `true` |
| Keys | `command` and `play_cmd`, the same as in [Configuration](configuration.md#plugin-keys) |

The types `simple`, `ovos_simple` and `ovos_audio_simple` are the types of `ovos-audio-plugin-simple`. When no entry matches, `load_service` logs `No CLI backends have been configured` and returns no service.

The legacy class uses the same player engine as the `ovos-media` backend. It does not use `PlaybackEvent`. It uses the callbacks of the `AudioBackend` class of `ovos-plugin-manager`:

| What happens | Call |
| :--- | :--- |
| The player process starts | `_track_start_callback(uri)` |
| The player ends or does not start | `_track_start_callback(None)` |
| The plugin finds no player, or the player choice raises an exception, for example for an unknown MIME type | `ocp_error()`, after the call above |

`ovos-audio` ends the track on `_track_start_callback(None)`, so the `ocp_error()` that follows sends nothing. A track that fails looks the same as a track that ends.

A track that `next` or `previous` replaces while it plays makes no call. For a play request, `ovos-audio` first stops the track that plays, and that track makes the call `_track_start_callback(None)`.

[Known limits](limits.md#legacy-ovos-audio-only) lists what this service does not do.

---
[← Prev](events.md) · [Home](index.md) · [Next →](limits.md)
