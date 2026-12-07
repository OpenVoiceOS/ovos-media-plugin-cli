"""TRACK_START comes only after the player process started (issue 26)."""
import threading
import unittest
from unittest.mock import patch

from ovos_plugin_manager.templates.media import PlaybackEvent
from ovos_utils.fakebus import FakeBus

import ovos_media_plugin_cli
from ovos_media_plugin_cli import CLIAudioService
from ovos_media_plugin_cli.audio import CLIOldAudioService
import test_conformance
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



class TestTrackStartReporterRaises(unittest.TestCase):
    """A TRACK_START reporter that raises leaves the loop watching the
    player, so a later stop() ends it."""

    def _run(self, service):
        reaped = threading.Event()
        reaped.set()
        process = test_conformance.HeldProcess(reaped)
        loop = threading.Thread(target=service._play_loop,
                                args=service._claim_track(), daemon=True)
        with patch.object(ovos_media_plugin_cli, "play_audio",
                          lambda uri, cmd: process):
            loop.start()
            self.assertTrue(self.raised.wait(5), "no TRACK_START report")
            stopper = threading.Thread(target=service.stop, daemon=True)
            stopper.start()
            stopper.join(5)
        self.assertFalse(stopper.is_alive(), "stop() hangs")
        loop.join(5)
        self.assertFalse(loop.is_alive(), "play loop still runs")
        self.assertEqual(process._returncode, -15)
        self.assertFalse(process.running)
        self.assertFalse(service._is_playing)

    def test_media_backend(self):
        self.raised = threading.Event()
        self.log = []
        service = CLIAudioService({"command": "fake-player"}, FakeBus())

        def reporter(event, **data):
            if event is PlaybackEvent.TRACK_START:
                self.raised.set()
                raise RuntimeError("host emit failed")
            self.log.append((event, data))

        service.bind_event_reporter(reporter)
        service.load_track(URI)
        self._run(service)
        self.assertEqual(self.log, [(PlaybackEvent.STOPPED, {"uri": URI})])

    def test_legacy_audio_service(self):
        self.raised = threading.Event()
        self.log = []
        service = CLIOldAudioService({"type": "ovos_cli"}, FakeBus(), "cli")

        def callback(uri):
            if uri is not None:
                self.raised.set()
                raise RuntimeError("host emit failed")
            self.log.append(uri)

        service._track_start_callback = callback
        service.load_track(URI)
        service._uri = URI
        self._run(service)
        self.assertEqual(self.log, [None])


if __name__ == "__main__":
    unittest.main()
