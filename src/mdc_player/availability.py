"""Low-frequency, per-file observations. No background thread lives past a poll."""
import asyncio
import time
from pathlib import Path
from weakref import WeakValueDictionary

from .mp4_prefix import inspect_mp4
from .tools import checked_stat
from .tools import identity as file_identity

TEMP = {".part", ".crdownload", ".!qb", ".td", ".downloading"}
_shared = WeakValueDictionary()


def media_suffix(source):
    if isinstance(source, Path):
        return (source.with_suffix("") if source.suffix.lower() in TEMP else source).suffix.lower()
    return Path(str(source).split("?", 1)[0].split("#", 1)[0]).suffix.lower()


def _fingerprint(path):
    stat = checked_stat(path)
    return file_identity(stat), stat.st_size, stat.st_mtime_ns


def initial_state(path):
    if not isinstance(path, Path):
        return None
    try:
        return _fingerprint(path), path.with_name(path.name + ".aria2").is_file()
    except (OSError, RuntimeError, ValueError):
        return None


class Availability:
    """One shared, rate-limited sampler per event loop and canonical file."""
    def __init__(self, path, initial):
        self.path = path
        (self.identity, self.size, self.stamp), sidecar = initial
        self.temporary = path.suffix.lower() in TEMP
        self._partial = self.temporary or sidecar
        self.fragmented = sidecar or path.suffix.lower() in {".!qb", ".td"}
        self.complete = False
        self.invalid = False
        self.limit = 0 if self.fragmented else self.size
        self.revision = 0
        self.speed = None
        self.last_change = self.sampled = time.monotonic()
        self.next_check = 0
        self.failures = 0
        self.pending = None
        self.has_sidecar = sidecar
        self.sampled_once = False
        self.mp4 = None

    @classmethod
    def acquire(cls, path, initial):
        key = asyncio.get_running_loop(), path, initial[0][0]
        monitor = _shared.get(key)
        if monitor is None or monitor.invalid or monitor.path != path or monitor.complete:
            monitor = _shared[key] = cls(path, initial)
        return monitor

    @property
    def needs_initial_check(self):
        return not self.sampled_once and (
            media_suffix(self.path) in {".mp4", ".m4v", ".mov"}
        )

    @property
    def partial(self):
        return self._partial

    @property
    def read_limit(self):
        return self.limit

    @property
    def direct_allowed(self):
        return not self.invalid and not self.needs_initial_check and (not self.partial or self.complete)

    def _read(self, playback_priority=False):
        path = self.path
        try:
            if path.resolve(strict=True) != path:
                return None
        except FileNotFoundError:
            if not self.temporary:
                return None
            path = path.with_suffix("")
            if path.resolve(strict=True) != path:
                return None
        identity, size, stamp = _fingerprint(path)
        sidecar = path.with_name(path.name + ".aria2").is_file()
        prefix = None
        if (identity == self.identity and size == self.size and size >= 1024 * 1024
                and media_suffix(path) in {".mp4", ".m4v", ".mov"}
                and not sidecar and path == self.path
                and (self.mp4 or not self.sampled_once or stamp != self.stamp)):
            prefix = inspect_mp4(path, size, self.mp4, playback_priority=playback_priority, expected=(identity, size))
        return path, (identity, size, stamp, sidecar), prefix

    async def poll(self, *, playback_priority=False):
        if self.invalid or (self.complete and not self.temporary) or time.monotonic() < self.next_check:
            return
        if self.pending is None:
            self.pending = asyncio.create_task(self._sample(playback_priority))
        await asyncio.shield(self.pending)

    async def _sample(self, playback_priority):
        try:
            result = await asyncio.to_thread(self._read, playback_priority)
            if result is None:
                self.invalid = True
                return
            path, (identity, size, stamp, sidecar), prefix = result
            self.failures = 0
            if identity != self.identity or size < self.size or (path != self.path and not identity[1]):
                self.invalid = True
                return
            now = time.monotonic()
            renamed = path != self.path
            if renamed:
                self.temporary = False
            changed = size > self.size
            if not self.sampled_once:
                # A failed first check can temporarily block a normal complete file.
                self._partial = self.temporary or self.has_sidecar
                self.sampled_once = True
            if self.mp4 and prefix is None and not renamed and not sidecar:
                # Size changes and transient index errors cannot widen a verified range.
                self.invalid = True
                return
            self.mp4 = prefix
            self._partial |= changed or sidecar or prefix is not None
            self.fragmented |= sidecar
            if prefix is not None:
                limit = prefix.offset
                self.complete = limit == size and not self.temporary
                self.speed = None
            elif not sidecar and not self.temporary and (renamed or self.has_sidecar):
                self.complete = True
                limit = size
            elif self.fragmented:
                limit = 0
            else:
                limit = size
                self.speed = round((size - self.size) / max(.001, now - self.sampled))
            if limit != self.limit or renamed or self.complete or (stamp != self.stamp and self.temporary
                                                                  and not self.fragmented):
                self.revision += 1
                self.last_change = now
            elif prefix and prefix.quarters and prefix.quarters.advanced:
                # Keep exploring the other cuts without waking prefix playback.
                self.last_change = now
            self.has_sidecar = sidecar
            self.sampled = now
            self.path, self.size, self.stamp = path, size, stamp
            self.limit = limit
        except (OSError, ValueError, RuntimeError):
            self.failures += 1
            # Keep a verified prefix through a short outage. Never assume that
            # a failed initial sample means a preallocated file is complete.
            if self.needs_initial_check:
                self._partial = True
                self.limit = 0
            if self.failures >= 3:
                self.invalid = True
        finally:
            # Catch up to already written data promptly. Once we hit a hole,
            # limit repeat reads, especially on a stalled network share.
            interval = .85
            if self.mp4 and not self.failures:
                if self.mp4.scanning:
                    interval = .15
                elif time.monotonic() - self.last_change < 10:
                    interval = .45
            self.next_check = time.monotonic() + interval
            self.pending = None

    def snapshot(self):
        active = self.partial and not self.complete
        state = {"active": active, "complete": self.complete, "revision": self.revision}
        if active:
            if self.mp4:
                state["playable"] = self.mp4.seconds
                state["scanning"] = self.mp4.scanning
                if self.mp4.quarters:
                    state["ranges"] = self.mp4.quarters.ranges
            state.update(ready=self.read_limit > 0, readable=self.read_limit, temporary=self.temporary,
                         speed=self.speed, stalled=time.monotonic() - self.last_change > 10,
                         downloaded=None if self.fragmented or self.mp4 else self.size)
        return state
