"""A play loop in its stop path terminates only the player that it started
(issue 34)."""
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
URI_A, URI_B, URI_C = "file:///a.wav", "file:///b.wav", "file:///c.wav"


class StallingService(CLIAudioService):
    """Stalls the play loop of A after its stop path read the stop signal."""

    loop_a = None

    def __init__(self, *args, **kwargs):
        self.at_hold, self.release = threading.Event(), threading.Event()
        self._true_reads_in_a = 0
        super().__init__(*args, **kwargs)

    @property
    def _stop_signal(self):
        value = self._signal
        if value and threading.current_thread() is self.loop_a:
            self._true_reads_in_a += 1
            if self._true_reads_in_a == 2:
                # the first read ends the wait loop, the second one is
                # `if self._stop_signal:`
                self.at_hold.set()
                assert self.release.wait(WAIT)
        return value

    @_stop_signal.setter
    def _stop_signal(self, value):
        self._signal = value


class TestLoopOwnsProcess(unittest.TestCase):

    @pytest.mark.xfail(strict=True, reason="OpenVoiceOS/ovos-media-plugin-cli#34", raises=AssertionError)
    def test_stalled_stop_path_leaves_later_player(self):
        events = []
        started = {uri: threading.Event() for uri in (URI_A, URI_B, URI_C)}
        service = StallingService({"command": "fake-player"}, FakeBus())

        def report(event, **data):
            events.append((event, data.get("uri", service._uri)))
            if event is PlaybackEvent.TRACK_START:
                started[service._uri].set()

        service.bind_event_reporter(report)

        reaped = threading.Event()
        reaped.set()
        players = {uri: HeldProcess(reaped) for uri in (URI_A, URI_B, URI_C)}
        loops = {}
        at_hold, release = service.at_hold, service.release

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
            stopper = threading.Thread(target=service.stop, daemon=True)
            stopper.start()
            self.assertTrue(at_hold.wait(WAIT))

            # B starts while the stop signal is still set, so its loop
            # stops B, and that ends the stop.
            start(URI_B)
            loops[URI_B].join(WAIT)
            self.assertFalse(loops[URI_B].is_alive())
            stopper.join(WAIT)
            self.assertFalse(stopper.is_alive(), "stop() hangs")

            start(URI_C)
            self.assertTrue(started[URI_C].wait(WAIT))
            release.set()
            loops[URI_A].join(WAIT)
            self.assertFalse(loops[URI_A].is_alive())

            self.assertTrue(players[URI_C].running)
            self.assertIs(service.process, players[URI_C])
            self.assertTrue(service._is_playing)

            players[URI_C].exit(0)
            loops[URI_C].join(WAIT)
            self.assertFalse(loops[URI_C].is_alive())

        # The names of the ends of A and B come from a stop that the start
        # of B overlaps (issue 19); this test pins only that C plays on.
        self.assertEqual(events, [
            (PlaybackEvent.TRACK_START, URI_A),
            (PlaybackEvent.TRACK_START, URI_B),
            (PlaybackEvent.END_OF_MEDIA, URI_B),
            (PlaybackEvent.TRACK_START, URI_C),
            (PlaybackEvent.END_OF_MEDIA, URI_A),
            (PlaybackEvent.END_OF_MEDIA, URI_C),
        ])


if __name__ == "__main__":
    unittest.main()
