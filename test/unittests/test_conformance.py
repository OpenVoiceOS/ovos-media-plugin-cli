"""MediaBackend v2 conformance of CLIAudioService, with ovoscope's harness.

The player subprocess is a fake process that runs until the test ends it.
"""
import threading
from unittest.mock import patch

from ovos_utils.fakebus import FakeBus
from ovos_plugin_manager.templates.media import PlaybackEvent
from ovoscope.media_backend import MediaBackendConformanceHarness

import ovos_media_plugin_cli
from ovos_media_plugin_cli import CLIAudioService
from test_natural_end import FakeProcess


class HeldProcess(FakeProcess):
    """A player process that runs until the test ends it.

    Like a real process, it still runs for one poll() after terminate() or
    kill(), and it exits only when `reaped` is set. A test can set `hold` to
    block the second poll() of the thread that saw the exit.
    """

    def __init__(self, reaped):
        super().__init__(returncode=None)
        self._reaped = reaped
        self._pending = None
        self._pending_polled = False
        self.hold = None
        self.at_hold = threading.Event()
        self._watcher = None

    @property
    def running(self):
        return self._returncode is None and self._pending is None

    def poll(self):
        if self._pending is not None:
            # no timed wait: the plugin gives up on a player after 10 polls
            self._reaped.wait()
            if self._pending_polled:
                self._returncode = self._pending
            self._pending_polled = True
        if self.hold is not None and self._returncode is not None:
            thread = threading.current_thread()
            if self._watcher is thread:
                self.at_hold.set()
                self.hold.wait()
            elif self._watcher is None and thread is not threading.main_thread():
                self._watcher = thread
        return self._returncode

    def exit(self, returncode):
        self._returncode = returncode

    def send_signal(self, sig):
        pass

    def terminate(self):
        self._pending = -15

    def kill(self):
        self._pending = -9


class RecordingThread(threading.Thread):
    """The plugin's Thread, recorded so that settle() can wait for it."""
    started = []

    def start(self):
        RecordingThread.started.append(self)
        super().start()


class TestCLIAudioServiceConformance(MediaBackendConformanceHarness):
    SUPPORTS_PAUSE = True
    SUPPORTS_FAILED_START = True
    SUPPORTS_LATE_EVENT = True
    CHECK_FAILED_START_ORDER = True
    CHECK_RESUME_NO_TRACK_START = True
    CHECK_FAILED_START_WHILE_PLAYING = True
    CHECK_STOP_WHILE_PAUSED = True
    CHECK_REPLAY = True
    REQUIRE_STOPPED = True
    REQUIRE_PAUSED = True
    LATE_EVENT_IS_REPORTED = True

    def setUp(self):
        self.processes = []
        self._spawn_fails = False
        self._first_track_ends_in_switch = False
        self.old_player_gone = threading.Event()
        self.old_player_gone.set()
        self.spawned = threading.Event()
        RecordingThread.started = []
        for target, fake in (("play_audio", self._spawn),
                             ("Thread", RecordingThread)):
            patcher = patch.object(ovos_media_plugin_cli, target, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        super().setUp()
        # after setUp, so that it runs before the shutdown of the backend
        self.addCleanup(self._end_threads)

    def _end_threads(self):
        self.old_player_gone.set()
        for process in self.processes:
            if process.hold is not None:
                process.hold.set()
            process.exit(0)
        for thread in RecordingThread.started:
            thread.join(self.event_timeout)
            assert not thread.is_alive(), f"{thread.name} still runs"

    def _spawn(self, uri, play_cmd):
        try:
            if self._spawn_fails:
                self._spawn_fails = False
                return None
            process = HeldProcess(self.old_player_gone)
            self.processes.append(process)
            return process
        finally:
            self.spawned.set()

    def make_backend(self):
        return CLIAudioService({"command": "fake-player"}, bus=FakeBus())

    def finish_track(self):
        self.processes[-1].exit(0)

    def fail_track(self):
        self.processes[-1].exit(1)

    def fail_next_start(self):
        self._spawn_fails = True

    def start(self, uri):
        """Track A ends by itself while track B is about to start.

        The play loop of A has passed its replaced-track check and waits in
        its next poll(); late_event_from() releases it.
        """
        if self._first_track_ends_in_switch and uri == self.uri_b:
            first = self.processes[-1]
            first.hold = threading.Event()
            first.exit(0)
            assert first.at_hold.wait(self.event_timeout), "loop A did not poll"
        self.spawned.clear()
        mark = super().start(uri)
        assert self.spawned.wait(self.event_timeout), "no player was spawned"
        return mark

    def late_event_from(self, uri):
        self.processes[0].hold.set()

    def settle(self):
        """Wait for every play loop that can still report.

        The loop of a track whose player runs waits for that player, so it
        is not joined.
        """
        *ended, last = RecordingThread.started
        if not (self.processes and self.processes[-1].running):
            ended.append(last)
        for thread in ended:
            thread.join(self.event_timeout)
            assert not thread.is_alive(), f"play loop {thread.name} did not end"

    def test_stop_between_spawn_and_track_start(self):
        """stop() after the player started and before TRACK_START: the
        player ends, and the events are only STOPPED."""
        spawn = self._spawn
        stop_called = threading.Event()
        stopper = threading.Thread(target=self.backend.stop, daemon=True)
        original_stop = self.backend._stop

        def stop():
            stop_called.set()
            return original_stop()

        def spawn_then_stop(uri, play_cmd):
            process = spawn(uri, play_cmd)
            stopper.start()
            assert stop_called.wait(self.event_timeout), "stop() not called"
            return process

        self.backend._stop = stop
        mark = self.recorder.mark()
        self.assertTrue(self.backend.load_track(self.uri_a))
        with patch.object(ovos_media_plugin_cli, "play_audio",
                          spawn_then_stop):
            self.backend.play()
            self.wait_event(PlaybackEvent.STOPPED, mark)
            stopper.join(self.event_timeout)
            self.settle_stop()
        self.assertFalse(self.processes[-1].running)
        self._assert_stop_events(self.recorder.since(mark), None)

    def test_stop_during_track_switch_reports_only_stopped(self):
        """The old player exits only after stop() is called."""
        self.old_player_gone.clear()
        stop = self.backend._stop

        def release_then_stop():
            self.old_player_gone.set()
            return stop()

        self.backend._stop = release_then_stop
        super().test_stop_during_track_switch_reports_only_stopped()

    def test_stop_after_late_end_stops_current_track(self):
        self._first_track_ends_in_switch = True
        self.start(self.uri_a)
        self.start(self.uri_b)
        self.late_event_from(self.uri_a)
        self.settle()
        stopped = self.backend.stop()
        self.assertTrue(stopped and not self.processes[-1].running,
                        f"stop() returned {stopped}; the player of track B "
                        f"runs: {self.processes[-1].running}")

    def test_late_event_carries_earlier_uri(self):
        self._first_track_ends_in_switch = True
        super().test_late_event_carries_earlier_uri()
