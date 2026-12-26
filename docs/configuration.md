# Configuration
<!-- agent-hint
covers: every config key that the plugin reads, the entry-point names, and how ovos-media selects the backend
source: pyproject.toml, ovos_media_plugin_cli/__init__.py:CLIBaseService.player_cmd, ovos-media ovos_media/media_backends/base.py
generated: no
verify: python3 docs/check_examples.py
see: events.md
-->

This page lists every key that the plugin reads from its config entry, and shows a config for `ovos-media` that selects the plugin.

## Example

```json
{
  "enable_old_audioservice": false,
  "media": {
    "preferred_audio_services": ["cli"],
    "audio_players": {
      "cli": {
        "module": "ovos-media-audio-plugin-cli",
        "aliases": ["cli", "command line"],
        "command": "ffplay -nodisp -autoexit"
      }
    }
  }
}
```

With this config, the plugin runs `ffplay -nodisp -autoexit <uri>` for each track.

## Steps

1. Put the config in `~/.config/mycroft/mycroft.conf`.
2. Give the entry the `module` key with the entry-point name `ovos-media-audio-plugin-cli`.
3. Name the backend in `preferred_audio_services`. The match is case-sensitive.
4. Restart `ovos-media`.

The names that select the backend depend on the entry:

| Entry in `audio_players` | Names that match |
| :--- | :--- |
| none | `ovos-media-audio-plugin-cli`, `cli` |
| with no `aliases` | the key of the entry, `ovos-media-audio-plugin-cli`, `cli` |
| with `aliases` | the key of the entry, and each alias |

The ovos-media [Configuration reference](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/configuration.md) describes the `media` block in full.

## Reference

### Entry-point names

| Group | Name | Object |
| :--- | :--- | :--- |
| `opm.media.audio` | `ovos-media-audio-plugin-cli` | `ovos_media_plugin_cli:CLIAudioService` |
| `mycroft.plugin.audioservice` | `ovos_cli` | `ovos_media_plugin_cli.audio` |

The second group is for [Legacy ovos-audio](legacy-audio.md).

### Plugin keys

| Key | Default | Effect | Read at |
| :--- | :--- | :--- | :--- |
| `command` | none | The player command. | `CLIBaseService.player_cmd` |
| `play_cmd` | none | Another name for `command`. The plugin reads it only when `command` is not set or is empty. | `CLIBaseService.player_cmd` |

With neither key, the plugin finds a player by itself. [System requirements](requirements.md#how-the-plugin-picks-a-player) gives the order.

The plugin splits the command on white space, with no shell, and adds the URI as the last argument. A command does not support quotes, pipes or a `{uri}` placeholder. The plugin removes `file://` from the URI first.

---
[← Prev](requirements.md) · [Home](index.md) · [Next →](events.md)
