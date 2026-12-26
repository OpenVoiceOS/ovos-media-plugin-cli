"""ovos-audio calls load_service once per mycroft.plugin.audioservice entry
point, with the whole Audio config, so the plugin must register one entry
point and claim the backend types of the retired ovos-audio-plugin-simple."""
import unittest
from importlib.metadata import entry_points

from ovos_utils.fakebus import FakeBus

from ovos_media_plugin_cli import audio
from ovos_media_plugin_cli.audio import CLIOldAudioService, load_service

# Audio section of the default mycroft.conf in ovos-config
DEFAULT_AUDIO = {
    "default-backend": "OCP",
    "preferred_audio_services": ["mpv", "vlc", "simple"],
    "backends": {
        "OCP": {"type": "ovos_common_play", "active": True},
        "simple": {"type": "ovos_audio_simple", "active": True},
    },
}


class TestLegacyTypes(unittest.TestCase):
    def test_one_legacy_entry_point(self):
        ours = [ep for ep in entry_points(group="mycroft.plugin.audioservice")
                if ep.value == "ovos_media_plugin_cli.audio"]
        self.assertEqual([ep.name for ep in ours], ["ovos_cli"])

    def test_default_simple_backend_gives_one_service(self):
        # one load_service call per entry point, as ovos-audio does
        eps = [ep for ep in entry_points(group="mycroft.plugin.audioservice")
               if ep.value == "ovos_media_plugin_cli.audio"]
        services = []
        for ep in eps:
            services += ep.load().load_service(DEFAULT_AUDIO, FakeBus())
        self.assertEqual(len(services), 1)
        self.assertIs(type(services[0]), CLIOldAudioService)
        self.assertEqual(services[0].name, "simple")

    def test_old_simple_types_load(self):
        for t in ("simple", "ovos_simple", "ovos_audio_simple"):
            cfg = {"backends": {"b": {"type": t}}}
            self.assertEqual(len(load_service(cfg, FakeBus())), 1, t)

    def test_module_has_no_autodetect(self):
        # opm's setup_audio_service prefers autodetect over load_service
        self.assertFalse(hasattr(audio, "autodetect"))
