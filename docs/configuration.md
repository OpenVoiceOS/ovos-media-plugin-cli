# Configuration
<!-- agent-hint
covers: every config key that the cli plugin reads, with its default and the line that reads it
source: ovos_media_plugin_cli/__init__.py:CLIBaseService.player_cmd
generated: no
verify: grep -q 'self.config.get("command") or self.config.get("play_cmd")' ovos_media_plugin_cli/__init__.py && grep -q 'play_wav_cmd = play_cmd.split() + \[uri\]' ovos_media_plugin_cli/__init__.py && grep -q '^ovos-media-audio-plugin-cli = ' pyproject.toml && python3 -c "import json,re; [json.loads(b) for b in re.findall(r'\x60\x60\x60json\n(.*?)\x60\x60\x60', open('docs/configuration.md').read(), re.S)]"
see: events.md
-->

This page lists every key that the plugin reads from its config entry, and shows a config for ovos-media that selects the plugin.

## Example

```json
{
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

1. Put the `media` block in `~/.config/mycroft/mycroft.conf`.
2. Give the entry the `module` key with the entry-point name `ovos-media-audio-plugin-cli`.
3. Name the backend in `preferred_audio_services`. ovos-media accepts the key of an `audio_players` entry or one of its `aliases`. The entry-point name of the plugin works only for an entry with no `aliases`, and for a plugin with no entry. The match is case-sensitive. In the example, `cli` matches the entry key.
4. Restart ovos-media. It reads the `audio_players` entries once at start-up.

The ovos-media [Configuration reference](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/configuration.md) describes the `media` block in full.

## Reference

### Entry-point names

| Group | Name | Object |
| :--- | :--- | :--- |
| `opm.media.audio` | `ovos-media-audio-plugin-cli` | `CLIAudioService` |
| `mycroft.plugin.audioservice` | `ovos_cli` | module `ovos_media_plugin_cli.audio`, see [Legacy ovos-audio](legacy-audio.md) |

### Plugin keys

| Key | Default | Effect | Read at |
| :--- | :--- | :--- | :--- |
| `command` | none | The player command. The plugin splits it on white space and adds the URI as the last argument. The plugin removes `file://` from a file URI first. | `CLIBaseService.player_cmd`: `self.config.get("command")` |
| `play_cmd` | none | Another name for `command`. The plugin reads it only when `command` is not set. | `CLIBaseService.player_cmd`: `self.config.get("play_cmd")` |

With neither key, the plugin finds a player by itself. [System requirements](requirements.md#how-the-plugin-picks-a-player) gives the order.

The plugin splits the command with `str.split()`, with no shell. A command does not support quotes, pipes or a `{uri}` placeholder.

---
[← System requirements](requirements.md) · [Home](index.md) · [Playback events →](events.md)
