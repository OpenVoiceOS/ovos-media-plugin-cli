"""MediaBackend v2 conformance of CLIAudioService, with ovoscope's harness.

The player subprocess is the fake process of test_natural_end, held running
until the test ends it.
"""
import threading
import time
from unittest.mock import patch

import pytest
from ovos_utils.fakebus import FakeBus
from ovoscope.media_backend import MediaBackendConformanceHarness

import ovos_media_plugin_cli
from ovos_media_plugin_cli import CLIAudioService
from test_natural_end import FakeProcess


class HeldProcess(FakeProcess):
    """A player process that runs until the test sets its return code."""

    def __init__(self):
        super().__init__(returncode=None)
        self.signals = []

    def poll(self):
        return self._returncode

    def exit(self, returncode):
        self._returncode = returncode

    def send_signal(self, sig):
        self.signals.append(sig)

    def terminate(self):
        self.exit(-15)

    def kill(self):
        self.exit(-9)


class RecordingThread(threading.Thread):
    """The plugin's Thread, recorded so that settle() can wait for it."""
    started = []

    def start(self):
        RecordingThread.started.append(self)
        super().start()


class TestCLIAudioServiceConformance(MediaBackendConformanceHarness):
    SUPPORTS_PAUSE = True
    SUPPORTS_FAILED_START = True
    # A replaced track's loop returns without a report, and the process
    # exits once, so the player has no late event.
    SUPPORTS_LATE_EVENT = False
    CHECK_FAILED_START_ORDER = True
    CHECK_RESUME_NO_TRACK_START = True

    def setUp(self):
        self.processes = []
        self._spawn_fails = False
        RecordingThread.started = []
        for target, fake in (("play_audio", self._spawn),
                             ("Thread", RecordingThread)):
            patcher = patch.object(ovos_media_plugin_cli, target, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        super().setUp()

    def _spawn(self, uri, play_cmd):
        if self._spawn_fails:
            self._spawn_fails = False
            return None
        process = HeldProcess()
        self.processes.append(process)
        return process

    def make_backend(self):
        return CLIAudioService({"command": "fake-player"}, bus=FakeBus())

    def finish_track(self):
        self.processes[-1].exit(0)

    def fail_track(self):
        self.processes[-1].exit(1)

    def fail_next_start(self):
        self._spawn_fails = True

    def settle(self):
        """Wait for each play loop that can still report.

        The loop of the track that plays waits for its player, so it is not
        joined.
        """
        deadline = time.monotonic() + self.event_timeout
        for thread in RecordingThread.started:
            while thread.is_alive() and not self._plays(thread):
                if time.monotonic() > deadline:
                    self.fail(f"play loop {thread.name} did not end")
                time.sleep(0.02)

    def _plays(self, thread):
        backend = self.backend
        return (thread is RecordingThread.started[-1]
                and backend._is_playing and not backend._stop_signal
                and backend.process is not None
                and backend.process.poll() is None)

    @pytest.mark.xfail(strict=True, reason="OpenVoiceOS/ovos-media-plugin-cli#26: "
                       "a failed start reports TRACK_START before ERROR")
    def test_failed_start_reports_no_track_start(self):
        super().test_failed_start_reports_no_track_start()
