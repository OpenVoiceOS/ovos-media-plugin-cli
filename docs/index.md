# ovos-media-plugin-cli documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

This plugin lets ovos-media and ovos-audio play audio through any command-line player.

The plugin supplies 2 backends: `ovos-media-audio-plugin-cli` for ovos-media and the legacy `ovos_cli` for ovos-audio. It has no video backend.

## Quickstart

```bash
uv pip install --prerelease=allow ovos-media-plugin-cli
```

```json
{
  "media": {
    "preferred_audio_services": ["ovos-media-audio-plugin-cli"]
  }
}
```

ovos-media loads every installed backend plugin, so this config needs no `audio_players` entry. The entry-point name selects the backend, and the plugin finds a player on the system.

## Pages

| Page | What you get there |
| :--- | :--- |
| [System requirements](requirements.md) | The players that the plugin finds, the URI schemes, and what the tests cover |
| [Configuration](configuration.md) | Every key that the plugin reads, with its default and the line that reads it |
| [Playback events](events.md) | Which `PlaybackEvent` the plugin reports, and the cause of each one |
| [Legacy ovos-audio](legacy-audio.md) | The `mycroft.plugin.audioservice` entry point and its config |
| [Known limits](limits.md) | Limits, with links to the open issues |

## Related pages in ovos-media

- [Playback backends](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backends.md)
- [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md)
- [Configuration reference](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/configuration.md)
- [Ecosystem](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/ecosystem.md)
