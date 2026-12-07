import mimetypes
import platform
import re
import shutil
import signal
import subprocess
import time
from threading import Lock, Thread
from time import sleep
from typing import Optional

from ovos_plugin_manager.templates.media import MediaBackend, AudioPlayerBackend, PlaybackEvent
from ovos_utils.log import LOG
from requests import Session


def find_mime(path):
    mime = None
    if path.startswith('http'):
        response = Session().head(path, allow_redirects=True)
        if 200 <= response.status_code < 300:
            mime = response.headers['content-type']
    if not mime:
        mime = mimetypes.guess_type(path)[0]
    # Remove any http address arguments
    if not mime:
        mime = mimetypes.guess_type(re.sub(r'\?.*$', '', path))[0]

    if mime:
        return mime.split('/')
    else:
        return (None, None)


def play_audio(uri, play_cmd):
    """ Play a audio file.

        Returns: subprocess.Popen object
    """
    play_wav_cmd = play_cmd.split() + [uri]

    try:
        return subprocess.Popen(play_wav_cmd)
    except Exception as e:
        LOG.error(f"Failed to play: {play_wav_cmd}")
        LOG.debug(f"Error: {e}")
        return None


class CLIBaseService(MediaBackend):
    """Framework-agnostic subprocess-based audio player.

    Holds all the playback logic (spawning/stopping a CLI player such as
    ``play``/``paplay``/``aplay``/``mpg123``, pause/resume via process signals,
    position estimation). It is shared by both backend flavours:

    * new ``ovos-media`` — :class:`CLIAudioService` (``AudioPlayerBackend``)
    * legacy ``ovos-audio`` — :class:`~ovos_media_plugin_cli.audio.CLIOldAudioService`
      (``AudioBackend``)

    so the two entry points drive the same engine with no duplicated logic.
    """
    sox_play = shutil.which("play")
    pulse_play = shutil.which("paplay")
    alsa_play = shutil.which("aplay")
    mpg123_play = shutil.which("mpg123")
    afplay = shutil.which("afplay")  # macOS

    # set_track_position is a no-op: a subprocess CLI player exposes no seek
    # control, so this backend has no seekable timeline to offer.
    supports_seek = False

    def __init__(self, config, bus=None):
        super().__init__(config, bus)
        self.process = None
        self._stop_signal = False
        self._is_playing = False
        self._paused = False
        self._uri = None
        self._play_seq = 0  # bumped by every play(), see _claim_track()
        self._start_lock = Lock()
        self.ts = 0

        self.supports_mime_hints = True
        mimetypes.init()

    def on_track_start(self):
        self.ts = time.time()
        self.report(PlaybackEvent.TRACK_START)

    def on_track_end(self, error=None, uri=None, seq=None, stopped=False):
        """The exit callback: the play() loop falls through here whenever
        the player process is no longer running, for any reason - it ended
        naturally, it was told to stop, or it (or spawning it) failed.

        While play turn ``seq`` is current, ``report_track_end`` picks the
        event: the base class reads and clears its own explicit-stop flag
        to pick STOPPED vs END_OF_MEDIA, and a non-None ``error`` (a
        nonzero subprocess exit code, or a spawn failure) always wins as
        ERROR - see ``report_track_end``'s docstring.

        A loop whose play turn a newer play() took still reports the end
        of its own track, and leaves the state of the newer track. The
        stop flag of the template belongs to the newer track, so this end
        is named from what the loop saw: ``stopped`` is True when the loop
        stopped its player for a stop signal.
        """
        if self._release_turn(seq):
            self.report_track_end(uri=uri or self._uri, error=error)
        elif error is not None:
            self.report(PlaybackEvent.ERROR, error=str(error), uri=uri)
        elif stopped:
            self.report(PlaybackEvent.STOPPED, uri=uri)
        else:
            self.report(PlaybackEvent.END_OF_MEDIA, uri=uri)

    def _release_turn(self, seq):
        """Reset the player state if play turn ``seq`` is still current.

        The check and the reset hold the lock that a start takes, so a
        play() cannot start between them. Returns whether it reset.
        """
        with self._start_lock:
            if seq is not None and seq != self._play_seq:
                return False
            self._is_playing = False
            self._paused = False
            self.process = None
            self._stop_signal = False
            self.ts = 0
            return True

    # player internals
    def _get_track(self, track_data):
        if isinstance(track_data, list):
            track = track_data[0]
            mime = track_data[1]
            mime = mime.split('/')
        else:  # Assume string
            track = track_data
            mime = find_mime(track)
        return track, mime

    def _stop_running_process(self, process):
        """Terminate ``process``; the caller resets ``self.process``."""
        if process is None or process.poll() is not None:
            return
        if self._paused and process is self.process:
            # pause() stops only self.process, and a stopped process
            # must continue before it can end
            process.send_signal(signal.SIGCONT)
        process.terminate()
        countdown = 10
        while process.poll() is None and countdown > 0:
            sleep(0.1)
            countdown -= 1

        if process.poll() is None:
            # Failed to shutdown when asked nicely.  Force the issue.
            LOG.debug("Killing currently playing audio...")
            process.kill()

    @property
    def player_cmd(self):
        """The CLI command used to play a stream.

        Resolution order:

        1. an explicit command from config (``command`` / ``play_cmd``) — the
           generic case: any CLI player you want, e.g. ``"mpv --no-terminal"`` or
           ``"cvlc --play-and-exit"``. The track URI is appended as the last arg.
        2. otherwise, the best available player is auto-detected for this platform
           via :func:`shutil.which` (sox ``play`` → mpg123/paplay/aplay on Linux,
           ``afplay`` on macOS).
        """
        # 1. explicit, user-configured command — fully generic
        cmd = self.config.get("command") or self.config.get("play_cmd")
        if cmd:
            return cmd

        # 2. auto-detect the best CLI player for this platform
        # sox should handle almost every format, but fails on some urls
        if self.sox_play:
            track = self._uri
            # NOTE: some urls like youtube streams will cause extension detection
            # to fail, let's handle it explicitly
            ext = track.split("?")[0].split(".")[-1]
            return self.sox_play + f" --type {ext}"

        # macOS
        if platform.system() == "Darwin" and self.afplay:
            return self.afplay

        track, mime = self._get_track(self._uri)
        LOG.debug(f'Mime info: {mime}')
        player = None
        if 'wav' in mime[1]:
            player = self.pulse_play
        elif self.mpg123_play:
            player = self.mpg123_play
        # fallback to alsa, only wav files will play correctly
        return player or self.alsa_play

    # audio service
    def supported_uris(self):
        uris = ['file', 'http']
        if self.sox_play:
            uris.append("https")
        return uris

    def load_track(self, uri: str, metadata: dict = None) -> bool:
        """ Load the track to be played on the next play() call. """
        self._uri = uri
        self.meta = metadata or {}
        return True

    def play(self):
        """ Play the loaded track and block until it ends or stops. """
        if not self._uri:
            # nothing loaded: no player to start, so nothing to report
            return
        self._play_loop(*self._claim_track())

    def _claim_track(self):
        """Take the next play turn for the loaded uri.

        A newer play() takes the next turn before it stops this one's
        player (see the check after the wait in _play_loop). The uri is
        kept because a load_track() for the next track may land while
        this one plays, and this track's end must carry this track's uri.
        """
        self._play_seq += 1
        return self._play_seq, self._uri

    def _play_loop(self, seq, track_uri):
        # One track starts at a time: a start that overlaps another could
        # stop the newer player, or leave its own player running unowned.
        with self._start_lock:
            if seq != self._play_seq:
                # replaced before it started: the newer track reports
                return
            # Stop any existing audio playback
            self._stop_running_process(self.process)
            self.process = None

            self._is_playing = True
            self._paused = False

            # Replace file:// uri's with normal paths
            uri = track_uri.replace('file://', '')

            error = None
            process = None
            try:
                process = self.process = play_audio(uri, self.player_cmd)
                if process is None:
                    error = "failed to spawn player process"
            except FileNotFoundError as e:
                LOG.error(f'Couldn\'t play audio, {e}')
                self.process = None
                error = e
            except Exception as e:
                LOG.exception(repr(e))
                self.process = None
                error = e
            if error is None:
                try:
                    self.on_track_start()
                except Exception:
                    LOG.exception("TRACK_START reporter failed")

        # Wait for completion or stop request. Each play() runs on its own
        # thread and watches its OWN player: a newer play() (next, previous,
        # a new request) stops this one's player and starts its own, and
        # watching self.process would follow that one instead - staying
        # behind until it ends and then reporting its end as well.
        while (process is not None and process.poll() is None
               and not self._stop_signal):
            sleep(0.25)

        if seq != self._play_seq:
            # replaced by a newer track: that one reports for itself
            return
        returncode = None
        stopped = self._stop_signal
        if stopped:
            # A newer track can own self.process by now. _release_turn
            # resets self.process only while this play turn is current.
            self._stop_running_process(process)
        elif process is not None:
            # a nonzero return code is an ERROR, never a natural end
            returncode = process.poll()

        if error is None and returncode:
            error = f"player process exited with code {returncode}"

        self.on_track_end(error=error, uri=track_uri, seq=seq, stopped=stopped)

    def _stop(self):
        """ Perform the actual stop; called by the base ``stop()``. """
        LOG.info('CLI player stop')
        if self._is_playing:
            self._stop_signal = True
            while self._is_playing:
                sleep(0.1)
            self._stop_signal = False
            return True
        return False

    def pause(self):
        """ Pause playback. """
        if self.process and not self._paused:
            # Suspend the playback process
            self.process.send_signal(signal.SIGSTOP)
            self._paused = True
            self.report(PlaybackEvent.PAUSED)

    def resume(self):
        """ Resume paused playback. """
        if self.process and self._paused:
            # Resume the playback process
            self.process.send_signal(signal.SIGCONT)
            self._paused = False
            self.report(PlaybackEvent.RESUMED)

    def lower_volume(self):
        """Lower volume.

        This method is used to implement audio ducking. It will be called when
        OpenVoiceOS is listening or speaking to make sure the media playing isn't
        interfering.
        """
        # Not available in this plugin

    def restore_volume(self):
        """Restore normal volume.

        Called when to restore the playback volume to previous level after
        OpenVoiceOS has lowered it using lower_volume().
        """
        # Not available in this plugin

    def get_track_length(self) -> Optional[int]:
        """Duration in milliseconds: None when nothing plays, else -1.

        A CLI player never reports a duration, and -1 is the MediaBackend
        value for a track that plays with no known end.
        """
        if not self.ts:
            return None
        return -1

    def get_track_position(self) -> Optional[int]:
        """Elapsed milliseconds since the player started, or None when
        nothing plays."""
        if self.ts:
            return int((time.time() - self.ts) * 1000)
        return None


class CLIAudioService(AudioPlayerBackend, CLIBaseService):
    """Subprocess CLI-command audio backend for the new ovos-media service.

    ``CLIBaseService`` is listed second; its concrete methods satisfy the
    abstract playback methods declared on ``AudioPlayerBackend``. All behaviour
    lives in :class:`CLIBaseService`.
    """

    def play(self):
        """Start the loaded track and return at once.

        ovos-media calls play() on its player thread, and pause/stop wait
        behind it. The player loop runs on its own thread; the play turn
        and uri are taken here, so fast loads keep their order.
        """
        if not self._uri:
            return
        Thread(target=self._play_loop, args=self._claim_track(),
               daemon=True).start()
