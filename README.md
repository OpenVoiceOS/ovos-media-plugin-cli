# ovos-media-plugin-cli
<!-- agent-hint
covers: what the plugin does, install, the smallest working config, links into docs/
source: pyproject.toml, ovos_media_plugin_cli/__init__.py
generated: no
verify: grep -q '^ovos-media-audio-plugin-cli = ' pyproject.toml && grep -q '"module": "ovos-media-audio-plugin-cli"' README.md && grep -q 'self.config.get("command") or self.config.get("play_cmd")' ovos_media_plugin_cli/__init__.py && python3 -c "import json,re; [json.loads(b) for b in re.findall(r'\x60\x60\x60json\n(.*?)\x60\x60\x60', open('README.md').read(), re.S)]"
see: docs/index.md
-->

This plugin plays audio with a command-line player. It runs the player as a subprocess and adds the track URI as the last argument. You can set the player command, or let the plugin find one on the system: sox `play`, `mpg123`, `paplay` or `aplay` on Linux, and `afplay` on macOS. [ovos-media](https://github.com/OpenVoiceOS/ovos-media) loads it as an audio backend. The legacy `ovos-audio` service loads it as an audio service.

## Install

```bash
uv pip install --prerelease=allow ovos-media-plugin-cli
```

Real playback needs a command-line player on the system. See [System requirements](docs/requirements.md).

## Smallest config

Put this block in `~/.config/mycroft/mycroft.conf`:

```json
{
  "media": {
    "preferred_audio_services": ["cli"],
    "audio_players": {
      "cli": {"module": "ovos-media-audio-plugin-cli", "command": "mpv --no-terminal"}
    }
  }
}
```

The name `cli` in `preferred_audio_services` works because the `audio_players` entry has the key `cli`. Without that entry, use the entry-point name `ovos-media-audio-plugin-cli`. Remove `command` to let the plugin find a player.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Index](docs/index.md) | The reading order of all pages |
| [System requirements](docs/requirements.md) | The players that the plugin finds, and what the tests cover |
| [Configuration](docs/configuration.md) | Every key that the plugin reads, with its default |
| [Playback events](docs/events.md) | Which `PlaybackEvent` the plugin reports, and when |
| [Legacy ovos-audio](docs/legacy-audio.md) | The `mycroft.plugin.audioservice` entry point |
| [Known limits](docs/limits.md) | Limits, with links to the open issues |

## License

Apache-2.0. See [LICENSE](LICENSE).
