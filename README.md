# ovos-media-plugin-cli
<!-- agent-hint
covers: what the plugin does, install, a config for ovos-media, the config keys, links into docs/
source: pyproject.toml, ovos_media_plugin_cli/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This plugin plays audio with a command-line player on an [OpenVoiceOS](https://github.com/OpenVoiceOS) system. It runs the player as a subprocess and adds the track URI as the last argument. You can set the player command, or let the plugin find a player: sox `play`, `afplay`, `paplay`, `mpg123` or `aplay`. [ovos-media](https://github.com/OpenVoiceOS/ovos-media) loads it as an audio backend. The legacy `ovos-audio` service loads it as an audio service.

## Install

```bash
uv pip install --prerelease=allow ovos-media-plugin-cli
```

The option `--prerelease=allow` is necessary, because the package and the `ovos-plugin-manager` versions that it needs are prereleases. Install it in the environment of `ovos-media` or `ovos-audio`, then restart that service.

The package does not supply a player. Install one on the system. See [System requirements](docs/requirements.md).

## Configuration

This config is for `ovos-media`. Put it in `~/.config/mycroft/mycroft.conf`:

```json
{
  "enable_old_audioservice": false,
  "media": {
    "preferred_audio_services": ["cli"],
    "audio_players": {
      "cli": {"module": "ovos-media-audio-plugin-cli", "command": "mpv --no-terminal"}
    }
  }
}
```

`enable_old_audioservice: false` stops the legacy audio service of `ovos-audio`, so that only `ovos-media` plays media.

| Key | Default | Effect |
| :--- | :--- | :--- |
| `command` | none | The player command. The plugin adds the track URI as the last argument. |
| `play_cmd` | none | Another name for `command`. |

With neither key, the plugin finds a player by itself. The `audio_players` entry is optional: `ovos-media` also loads the plugin with no entry, and the name `cli` in `preferred_audio_services` selects it.

For the legacy `ovos-audio` service, see [Legacy ovos-audio](docs/legacy-audio.md).

## Documentation

The [documentation index](docs/index.md) gives the reading order of the pages.

| Page | What you get there |
| :--- | :--- |
| [System requirements](docs/requirements.md) | The players that the plugin finds, the URI schemes and the controls |
| [Configuration](docs/configuration.md) | Every key that the plugin reads, and how `ovos-media` selects the backend |
| [Playback events](docs/events.md) | Which `PlaybackEvent` the plugin reports, and when |
| [Legacy ovos-audio](docs/legacy-audio.md) | The config and the behavior on `ovos-audio` |
| [Known limits](docs/limits.md) | What the plugin does not do, with the open issues |
| [Media playback plugins (OVOS technical manual)](https://openvoiceos.github.io/beta-technical-manual/media-plugins/) | This plugin beside the other playback backends |

## License

Apache-2.0. See [LICENSE](LICENSE).
