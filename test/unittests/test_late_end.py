"""A track that ends by itself while the next play() starts reports its own
end late. That end must leave the state of the track that replaced it.
"""
import threading
import unittest
from unittest.mock import patch

from ovos_plugin_manager.templates.media import PlaybackEvent
from ovos_utils.fakebus import FakeBus

from ovos_media_plugin_cli import CLIAudioService

WAIT = 10


class EndedPlayer:
    """A player that has exited. The second poll() of the thread that saw
    the exit blocks until released."""

    def __init__(self):
        self.watcher = None
        self.at_last_poll = threading.Event()
        self.release = threading.Event()

    def poll(self):
        thread = threading.current_thread()
        if self.watcher is None:
            self.watcher = thread
        elif self.watcher is thread:
            self.at_last_poll.set()
            assert self.release.wait(WAIT)
        return 0


class RunningPlayer:
    def __init__(self):
        self.exited = False
        self.polled = threading.Event()

    def poll(self):
        self.polled.set()
        return 0 if self.exited else None


class TestLateEnd(unittest.TestCase):

    def test_late_end_keeps_state_of_current_track(self):
        events = []
        uri_a, uri_b = "file:///a.wav", "file:///b.wav"

        def report(event, **data):
            events.append((event, data.get("uri")))

        player_a, player_b = EndedPlayer(), RunningPlayer()
        service = CLIAudioService({"command": "play"}, bus=FakeBus())
        service.bind_event_reporter(report)
        loops = []

        def start(uri):
            service.load_track(uri)
            loop = threading.Thread(target=service._play_loop,
                                    args=service._claim_track(), daemon=True)
            loops.append(loop)
            loop.start()

        with patch("ovos_media_plugin_cli.play_audio",
                   side_effect=[player_a, player_b]):
            start(uri_a)
            self.assertTrue(player_a.at_last_poll.wait(WAIT))
            start(uri_b)
            self.assertTrue(player_b.polled.wait(WAIT))
            player_a.release.set()
            loops[0].join(WAIT)
            self.assertFalse(loops[0].is_alive())

            self.assertTrue(service._is_playing)
            self.assertIs(service.process, player_b)
            self.assertIn((PlaybackEvent.END_OF_MEDIA, uri_a), events)

            player_b.exited = True
            loops[1].join(WAIT)
            self.assertFalse(loops[1].is_alive())
            self.assertIn((PlaybackEvent.END_OF_MEDIA, uri_b), events)


if __name__ == "__main__":
    unittest.main()
