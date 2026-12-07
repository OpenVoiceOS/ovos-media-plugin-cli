"""TRACK_START comes only after the player process started (issue 26)."""
import unittest
from unittest.mock import patch

from ovos_plugin_manager.templates.media import PlaybackEvent
from ovos_utils.fakebus import FakeBus

import ovos_media_plugin_cli
from ovos_media_plugin_cli import CLIAudioService
from test_natural_end import FakeProcess

URI = "file:///tmp/track.wav"


class TestTrackStartOrder(unittest.TestCase):

    def _service(self, command):
        service = CLIAudioService({"command": command}, FakeBus())
        self.log = []
        service.bind_event_reporter(
            lambda event, **data: self.log.append((event, data)))
        service.load_track(URI)
        return service

    def test_missing_binary_reports_only_error(self):
        service = self._service("no-such-player-binary-xyz")
        service._play_loop(*service._claim_track())
        self.assertEqual(self.log, [(PlaybackEvent.ERROR, {
            "error": "failed to spawn player process", "uri": URI})])

    def test_track_start_comes_after_spawn(self):
        service = self._service("fake-player")

        def spawn(uri, play_cmd):
            self.log.append(("spawn", uri))
            return FakeProcess(returncode=0)

        with patch.object(ovos_media_plugin_cli, "play_audio", spawn), \
                patch.object(ovos_media_plugin_cli, "sleep"):
            service._play_loop(*service._claim_track())
        self.assertEqual(self.log, [
            ("spawn", "/tmp/track.wav"),
            (PlaybackEvent.TRACK_START, {}),
            (PlaybackEvent.END_OF_MEDIA, {"uri": URI})])


if __name__ == "__main__":
    unittest.main()
