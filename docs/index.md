# ovos-media-plugin-cli documentation
<!-- agent-hint
covers: the reading order of the docs, a quickstart and one line for each page
source: docs/, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: ../README.md
-->

This plugin lets `ovos-media` and `ovos-audio` play audio through a command-line player.

The plugin supplies 2 backends: `ovos-media-audio-plugin-cli` for `ovos-media` and `ovos_cli` for the legacy `ovos-audio`. It has no video backend.

## Quickstart

The [README](../README.md#install) tells why the install needs `--prerelease=allow`.

```bash
uv pip install --prerelease=allow ovos-media ovos-media-plugin-cli
```

```json
{
  "enable_old_audioservice": false,
  "media": {
    "preferred_audio_services": ["cli"]
  }
}
```

`ovos-media` loads every installed local backend plugin, so this config needs no `audio_players` entry. The name `cli` selects this backend, and the plugin finds a player on the system.

## Pages

| Page | What you get there |
| :--- | :--- |
| [System requirements](requirements.md) | The players that the plugin finds, the URI schemes, the controls and the tests |
| [Configuration](configuration.md) | Every key that the plugin reads, with its default, and how `ovos-media` selects the backend |
| [Playback events](events.md) | Which `PlaybackEvent` the plugin reports, and the cause of each one |
| [Legacy ovos-audio](legacy-audio.md) | The `mycroft.plugin.audioservice` entry point, its config and its behavior |
| [Known limits](limits.md) | What the plugin does not do, with the open issues |

## Related pages in ovos-media

- [Playback backends](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backends.md)
- [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md)
- [Configuration reference](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/configuration.md)
- [Ecosystem](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/ecosystem.md)
