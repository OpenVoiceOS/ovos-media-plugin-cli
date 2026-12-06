# Known limits
<!-- agent-hint
covers: the known limits of the cli plugin, each with its open issue or its code line
source: ovos_media_plugin_cli/__init__.py, gh issue list -R OpenVoiceOS/ovos-media-plugin-cli
generated: no
verify: f=ovos_media_plugin_cli/__init__.py; grep -q '# Not available in this plugin' $f && grep -q 'return self.sox_play + f" --type {ext}"' $f && grep -q "if 'wav' in mime\[1\]:" $f && grep -q 'self.report(PlaybackEvent.TRACK_START)' $f
see: index.md
-->

This page lists the limits of the plugin that a user can meet, and the issue that tracks each one.

## Example

```bash
gh issue list -R OpenVoiceOS/ovos-media-plugin-cli --state open
```

This command prints the open issues of the repository.

## Limits

| Limit | Where | Issue |
| :--- | :--- | :--- |
| A stop or a pause during the start-up of a track that replaced another track reports the wrong event. | `CLIBaseService._play_loop` | [#19](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/19) |
| No volume ducking: `lower_volume()` and `restore_volume()` do nothing, so the track plays at full volume under speech. | `CLIBaseService.lower_volume` | none |
| No seek. | `can_seek` is `False` | none |
| `TRACK_START` comes before the player starts and has no `uri`. A player that fails to start gives `TRACK_START`, then `ERROR`. | `CLIBaseService.on_track_start` | [#26](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/26) |
| A track that ends by itself while the next `play()` arrives reports its end after the next track started, and clears the state of the next track. `stop()` then returns `False` and the player of the next track keeps running. | `CLIBaseService._play_loop` | [#30](https://github.com/OpenVoiceOS/ovos-media-plugin-cli/issues/30) |
| With sox, the `--type` value comes from the URI text. A stream URL with no file extension gives a wrong type. | `CLIBaseService.player_cmd` | none |
| With no sox and no `command`, a track with an unknown MIME type raises `TypeError` in the player choice. | `CLIBaseService.player_cmd` | none |
| `https` is in the scheme list only when sox `play` is on the `PATH`, also when `command` names a player that plays `https`. | `CLIBaseService.supported_uris` | none |
| Real playback needs a command-line player on the system. | [System requirements](requirements.md) | none |

---
[← Legacy ovos-audio](legacy-audio.md) · [Home](index.md)
