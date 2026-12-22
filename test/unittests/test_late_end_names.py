"""The late end of a track that ended by itself does not take the stop of
the track that replaced it (issue 33)."""
import threading
import unittest
from unittest.mock import patch

import pytest

from ovos_plugin_manager.templates.media import PlaybackEvent
from ovos_utils.fakebus import FakeBus

import ovos_media_plugin_cli
from ovos_media_plugin_cli import CLIAudioService
from test_conformance import HeldProcess

WAIT = 10
URI_A, URI_B = "file:///a.wav", "file:///b.wav"


class LateEndService(CLIAudioService):
    """The stop releases the loop of A before it sets the stop signal, and
    waits until that loop ends."""

    loop_a = None
    hold_a = None

    @property
    def _stop_signal(self):
        return self._signal

    @_stop_signal.setter
    def _stop_signal(self, value):
        if value and self.hold_a is not None and not self.hold_a.is_set():
            self.hold_a.set()
            self.loop_a.join(WAIT)
        self._signal = value


class TestLateEndNames(unittest.TestCase):

    @pytest.mark.xfail(strict=True, reason="OpenVoiceOS/ovos-media-plugin-cli#33", raises=AssertionError)
    def test_late_end_keeps_its_name_and_stop_goes_to_current(self):
        events = []
        started = {URI_A: threading.Event(), URI_B: threading.Event()}
        service = LateEndService({"command": "fake-player"}, FakeBus())

        def report(event, **data):
            events.append((event, data.get("uri", service._uri)))
            if event is PlaybackEvent.TRACK_START:
                started[service._uri].set()

        service.bind_event_reporter(report)

        reaped = threading.Event()
        reaped.set()
        players = {uri: HeldProcess(reaped) for uri in (URI_A, URI_B)}
        # hold the loop of A at its poll after the play turn check
        players[URI_A].hold = service.hold_a = threading.Event()
        loops = {}

        def start(uri):
            service.load_track(uri)
            loops[uri] = threading.Thread(
                target=service._play_loop, args=service._claim_track(),
                daemon=True)
            if uri == URI_A:
                service.loop_a = loops[uri]
            loops[uri].start()

        with patch.object(ovos_media_plugin_cli, "play_audio",
                          lambda uri, cmd: players["file://" + uri]):
            start(URI_A)
            self.assertTrue(started[URI_A].wait(WAIT))
            players[URI_A].exit(0)
            self.assertTrue(players[URI_A].at_hold.wait(WAIT))

            start(URI_B)
            self.assertTrue(started[URI_B].wait(WAIT))

            self.assertTrue(service.stop())
            self.assertFalse(loops[URI_A].is_alive())
            loops[URI_B].join(WAIT)
            self.assertFalse(loops[URI_B].is_alive())

        self.assertEqual(events, [
            (PlaybackEvent.TRACK_START, URI_A),
            (PlaybackEvent.TRACK_START, URI_B),
            (PlaybackEvent.END_OF_MEDIA, URI_A),
            (PlaybackEvent.STOPPED, URI_B),
        ])
        self.assertFalse(players[URI_B].running)


if __name__ == "__main__":
    unittest.main()
