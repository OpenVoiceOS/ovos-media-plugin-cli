# Legacy ovos-audio
<!-- agent-hint
covers: the mycroft.plugin.audioservice entry point, its config and how it reports playback to ovos-audio
source: pyproject.toml, ovos_media_plugin_cli/audio.py:load_service, ovos_media_plugin_cli/audio.py:CLIOldAudioService
generated: no
verify: grep -q '^ovos_cli = "ovos_media_plugin_cli.audio"' pyproject.toml && grep -q "^LEGACY_TYPES = ('cli', 'ovos_cli', 'simple', 'ovos_simple', 'ovos_audio_simple')" ovos_media_plugin_cli/audio.py && grep -q "get('type') in LEGACY_TYPES" ovos_media_plugin_cli/audio.py && grep -q "backends\[b\].get('active', True)" ovos_media_plugin_cli/audio.py && python3 -c "import json,re; [json.loads(b) for b in re.findall(r'\x60\x60\x60json\n(.*?)\x60\x60\x60', open('docs/legacy-audio.md').read(), re.S)]"
see: limits.md
-->

This page tells you how to use the plugin with the legacy `ovos-audio` service instead of ovos-media.

## Example

```json
{
  "Audio": {
    "backends": {
      "cli": {"type": "cli", "active": true, "command": "mpv --no-terminal"}
    }
  }
}
```

## Steps

1. Install the plugin in the environment of `ovos-audio`.
2. Add a backend entry with `"type": "cli"` (or `"ovos_cli"`) under `Audio.backends`.
3. Restart ovos-audio.

## Reference

| Item | Value |
| :--- | :--- |
| Entry-point group | `mycroft.plugin.audioservice` |
| Entry-point name | `ovos_cli`, which points to the module `ovos_media_plugin_cli.audio` |
| Loader | `load_service(base_config, bus)` makes one `CLIOldAudioService` for each matching entry in `backends` |
| Accepted `type` values | `cli`, `ovos_cli`, and the three types of the retired `ovos-audio-plugin-simple`: `simple`, `ovos_simple`, `ovos_audio_simple` |
| `active` default | `true` |
| Keys | `command` and `play_cmd`, the same as in [Configuration](configuration.md#plugin-keys) |

When no entry matches, `load_service` logs `No CLI backends have been configured` and returns no service.

The legacy class uses the same player engine as the ovos-media backend. It does not use `PlaybackEvent`. It uses the `AudioBackend` callbacks of `ovos-plugin-manager`:

| What happens | Call |
| :--- | :--- |
| The player starts | `_track_start_callback(uri)` |
| The player ends, for any reason | `_track_start_callback(None)` |
| The player does not start because of an exception | `ocp_error()` |

A player that exits with a code other than 0 does not call `ocp_error()`.

---
[← Playback events](events.md) · [Home](index.md) · [Known limits →](limits.md)
