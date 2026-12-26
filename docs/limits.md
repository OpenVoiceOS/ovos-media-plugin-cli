# Known limits
<!-- agent-hint
covers: the limits of the plugin that a user can meet, each with its open issue when one exists
source: ovos_media_plugin_cli/__init__.py, ovos_media_plugin_cli/audio.py, gh issue list -R OpenVoiceOS/ovos-media-plugin-cli
generated: no
verify: python3 docs/check_examples.py
see: index.md
-->

This page lists the limits of the plugin that a user can meet, and the issue that tracks each one.

## Example

A player command avoids the limits of [#25](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/25) that concern the player choice:

```json
{
  "media": {
    "audio_players": {
      "cli": {"module": "ovos-media-audio-plugin-cli", "command": "ffplay -nodisp -autoexit"}
    }
  }
}
```

## Both services

| Limit | What to do | Issue |
| :--- | :--- | :--- |
| A `file://` URI with percent-encoded characters, such as `%20`, does not play. The plugin does not decode them. | Send the URI with the plain path. | [#51](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/51) |
| With `play` and no `command`, the `--type` value comes from the URI text. A stream URL with no file extension gets a wrong type. | Set `command`. | [#25](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/25) |
| With no `play`, no `afplay` on macOS and no `command`, a track with an unknown MIME type fails. | Set `command`. | [#25](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/25) |
| With no `command` and no `play`, the plugin can send a `HEAD` request for an `http` URI. This request has no timeout. | Set `command`. | [#25](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/25) |
| `https` is in the scheme list only when `play` is found, also when `command` names a player that plays `https`. | Install sox. | [#25](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/25) |
| A `pause()` during the start-up of a track that replaced another track acts on the old track, and then the new track plays. A `stop()` during that start-up lets the new player start, and then stops it. | For a pause, send it again after the new track starts. | [#19](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/19) |
| The plugin does not lower the volume, so the track keeps its volume under speech. | none | none |
| The reported position includes the paused time. | none | none |
| No seek. | none | none |

## Legacy ovos-audio only

| Limit | What to do | Issue |
| :--- | :--- | :--- |
| A list of tracks does not advance by itself. At the end of a track, the next one does not start. The `repeat` option has no effect. | Send `mycroft.audio.service.next` to start the next track. | none |
| A track that fails looks the same as a track that ends. | For a player that does not start, read the log of `ovos-audio`. | none |
| The track information request returns an empty reply. | none | none |

---
[← Prev](legacy-audio.md) · [Home](index.md)
