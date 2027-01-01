"""Estimate playable ranges of a preallocated, fast-start MP4.

This is a fallback for files without downloader metadata. Zero-filled blocks
are evidence of missing data, not a substitute for piece integrity checks.
"""
import struct
import time

from .tools import open_verified

BLOCK = 16 * 1024
MAX_INDEX = 16 * 1024 * 1024
_ZERO = bytes(BLOCK)


def _boxes(data):
    pos = 0
    for _ in range(4096):
        if pos == len(data):
            return
        size, kind = struct.unpack_from(">I4s", data, pos)
        header = 8
        if size == 1:
            size, = struct.unpack_from(">Q", data, pos + 8)
            header = 16
        if size < header or pos + size > len(data):
            raise ValueError("Invalid MP4 box")
        yield kind, data[pos + header:pos + size]
        pos += size
    raise ValueError("Too many MP4 boxes")


def _table(data, fmt):
    count, = struct.unpack_from(">I", data, 4)
    if not count or count > 250_000 or len(data) != 8 + count * struct.calcsize(fmt):
        raise ValueError("Invalid MP4 table")
    return struct.iter_unpack(fmt, data[8:])


class _Track:
    """Keep index views local to their MP4, shared by prefix and seek scans."""
    def __init__(self, box):
        self.tables = _track_tables(box)


def _track_tables(track):
    if isinstance(track, _Track):
        return track.tables
    media = dict(_boxes(track))[b"mdia"]
    fields = dict(_boxes(media))
    if bytes(fields[b"hdlr"][8:12]) not in (b"vide", b"soun"):
        return None
    header = fields[b"mdhd"]
    scale, = struct.unpack_from(">I", header, 20 if header[0] else 12)
    tables = dict(_boxes(dict(_boxes(fields[b"minf"]))[b"stbl"]))
    offsets = tables.get(b"stco")
    fmt = ">I"
    if offsets is None:
        offsets, fmt = tables[b"co64"], ">Q"
    count, = struct.unpack_from(">I", offsets, 4)
    stride = struct.calcsize(fmt)
    if not scale or not count or len(offsets) != 8 + count * stride:
        raise ValueError("Bad MP4 offsets")
    return fields[b"hdlr"][8:12] == b"vide", scale, tables, offsets, fmt, count, stride


def _track_time(track, limit):
    parsed = _track_tables(track)
    if not parsed:
        return None
    _, scale, tables, offsets, fmt, count, stride = parsed
    # Locate the chunk containing the boundary using the chunk offset table.
    low, high = 0, count
    while low < high:
        mid = (low + high) // 2
        offset, = struct.unpack_from(fmt, offsets, 8 + mid * stride)
        if offset < limit:
            low = mid + 1
        else:
            high = mid
    if not low:
        return 0.0
    samples = previous = per_chunk = 0
    for first, length, _ in _table(tables[b"stsc"], ">III"):
        if first <= previous or not length or (previous == 0 and first != 1):
            raise ValueError("Bad MP4 chunk run")
        if first > low:
            break
        samples += (first - previous) * per_chunk
        previous, per_chunk = first, length
    samples += (low - previous) * per_chunk
    # A video-only MP4 may store the entire track in a single chunk.
    # Use sample sizes to exclude a packet straddling the first gap.
    if b"stsz" in tables:
        sizes = tables[b"stsz"]
        fixed, total = struct.unpack_from(">II", sizes, 4)
        start, = struct.unpack_from(fmt, offsets, 8 + (low - 1) * stride)
        remaining = limit - start
        if samples + per_chunk > total:
            raise ValueError("Bad MP4 sample count")
        if fixed:
            samples += min(per_chunk, remaining // fixed)
        else:
            if len(sizes) != 12 + total * 4 or per_chunk > 500_000:
                raise ValueError("Unsupported MP4 sample sizes")
            for i in range(samples, samples + per_chunk):
                length, = struct.unpack_from(">I", sizes, 12 + i * 4)
                if length > remaining:
                    break
                remaining -= length
                samples += 1
    ticks = 0
    for n, delta in _table(tables[b"stts"], ">II"):
        ticks += min(samples, n) * delta
        if n >= samples:
            return ticks / scale
        samples -= n
    raise ValueError("Incomplete MP4 timing table")


def _seek_start(parsed, seconds, *, sync_mode="previous"):
    """Map decode time to a sync sample and its byte offset."""
    video, scale, tables, offsets, fmt, count, stride = parsed
    sample = ticks = 0
    runs = tables[b"stts"]
    for n, delta in _table(runs, ">II"):
        if not delta:
            raise ValueError("Invalid sample duration")
        if ticks + n * delta > seconds * scale:
            sample += int((seconds * scale - ticks) // delta)
            break
        sample += n
        ticks += n * delta
    else:
        raise ValueError("Seek past track")
    if video and sync_mode != "exact" and b"stss" in tables:
        sync = None
        for number, in _table(tables[b"stss"], ">I"):
            if sync_mode == "next":
                if number >= sample + 1:
                    sync = number - 1
                    break
                continue
            if number > sample + 1:
                break
            sync = number - 1
        if sync is None or sync < 0:
            raise ValueError("Missing keyframe")
        sample = sync
    left = sample
    ticks = 0
    for n, delta in _table(runs, ">II"):
        ticks += min(left, n) * delta
        if left <= n:
            break
        left -= n
    absolute = sample
    previous = length = 0
    for first, per_chunk, _ in _table(tables[b"stsc"], ">III"):
        if first <= previous or first > count or not per_chunk or (not previous and first != 1):
            raise ValueError("Bad chunk run")
        span = (first - previous) * length
        if sample < span:
            break
        sample -= span
        previous, length = first, per_chunk
    chunk, within = divmod(sample, length)
    index = previous - 1 + chunk
    if index >= count:
        raise ValueError("Invalid chunk")
    offset, = struct.unpack_from(fmt, offsets, 8 + index * stride)
    # Include only samples from the chosen sync point onward.
    if within:
        sizes = tables[b"stsz"]
        fixed, total = struct.unpack_from(">II", sizes, 4)
        if fixed:
            offset += within * fixed
        else:
            if total > 500_000 or len(sizes) != 12 + total * 4:
                raise ValueError("Unsupported sample sizes")
            start = 12 + (absolute - within) * 4
            offset += sum(n for n, in struct.iter_unpack(">I", sizes[start:start + within * 4]))
    return ticks / scale, offset


def seek_window(path, prefix, target, previous=None):
    """Check a bounded region independently of the shared sequential scan."""
    try:
        window = previous
        if window is None:
            tracks = [data for track in prefix.tracks if (data := _track_tables(track))]
            starts = [_seek_start(data, max(0, target - .25)) for data in tracks if data[0]]
            origin = min(t for t, _ in starts)
            starts.extend(_seek_start(data, origin) for data in tracks if not data[0])
            start = min(pos for _, pos in starts) // BLOCK * BLOCK
            if start >= prefix.size:
                return None
            window = MP4Prefix(prefix.size, start, prefix.tracks)
        file, info = open_verified(path)
        with file:
            if info.st_size != prefix.size:
                return None
            window.advance(file, budget=.45, blocks=2048)
        if window.offset == prefix.size:
            window.seconds = min(t for track in prefix.tracks
                                 if (t := _track_time(track, prefix.size)) is not None)
        if window.seconds >= target + 1 or window.offset == prefix.size and window.seconds > target:
            return window
    except (OSError, ValueError, IndexError, KeyError, struct.error, OverflowError):
        pass
    return None


def _index(file, size):
    pos = 0
    moov = None
    for _ in range(64):
        file.seek(pos)
        length, kind = struct.unpack(">I4s", file.read(8))
        header = 8
        if length == 1:
            length, = struct.unpack(">Q", file.read(8))
            header = 16
        if length < header or pos + length > size:
            return None
        if kind == b"moov" and length <= MAX_INDEX:
            moov = pos + header, length - header
        if kind == b"mdat":
            if not moov or pos + length != size:
                return None
            file.seek(moov[0])
            data = memoryview(file.read(moov[1]))
            tracks = [box for name, box in _boxes(data) if name == b"trak"]
            if not 1 <= len(tracks) <= 16:
                return None
            return pos + header, [_Track(box) for box in tracks]
        pos += length
    return None


BATCH_BLOCKS = 16
MAX_QUARTER_BATCH = 64  # 1 MiB per direction on fast storage


def _read_blocks(file, pos, count, backward=False):
    """Read one contiguous batch and count present blocks from the boundary."""
    file.seek(pos)
    data = file.read(count * BLOCK)
    if len(data) != count * BLOCK:
        return 0
    offsets = range(0, len(data), BLOCK)
    if backward:
        offsets = reversed(offsets)
    for present, offset in enumerate(offsets):
        if data[offset:offset + BLOCK] == _ZERO:
            return present
    return count


class QuarterScan:
    """Expand aligned byte intervals from time-based cuts, independently of the prefix."""

    def __init__(self, prefix):
        self.tracks, self.tables = [], []
        for track in prefix.tracks:
            parsed = _track_tables(track)
            if parsed:
                self.tracks.append(track)
                self.tables.append(parsed)
        video = next(data for data in self.tables if data[0])
        duration = min(_track_time(track, prefix.size) for track in self.tracks)
        self.spans = []
        for part in (1, 2, 3):
            _, pos = _seek_start(video, duration * part / 4, sync_mode="exact")
            pos = pos // BLOCK * BLOCK
            if prefix.offset < pos < prefix.size:
                self.spans.append([pos, pos])
        self.last = None
        self.cursor = 0
        self.retry = {}
        self.batch_blocks = BATCH_BLOCKS
        self.next_read = 0
        self.advanced = False
        self.ranges = []

    def advance(self, file, prefix, deadline, blocks):
        self.advanced = False
        now = time.monotonic()
        if blocks and self.spans and self.next_read <= now < deadline:
            for _ in self.spans:
                span = self.spans[self.cursor % len(self.spans)]
                self.cursor += 1
                if span[0] <= prefix.offset:
                    continue
                attempted = False
                for side in (0, 1):
                    pos = span[side]
                    other = [pair for pair in self.spans if pair is not span]
                    if side == 0:
                        boundary = max([prefix.offset, *(right for _, right in other if right <= pos)])
                        room = pos - boundary
                    else:
                        boundary = min([prefix.size, *(left for left, _ in other if left >= pos)])
                        room = boundary - pos
                    failures, retry_at = self.retry.get((side, pos), (0, 0))
                    count = min(blocks, self.batch_blocks, room // BLOCK)
                    if not count or time.monotonic() < retry_at or time.monotonic() >= deadline:
                        continue
                    attempted = True
                    started = time.monotonic()
                    start = pos if side else pos - count * BLOCK
                    found = _read_blocks(file, start, count, backward=not side)
                    finished = time.monotonic()
                    blocks -= count
                    self.retry.pop((side, pos), None)
                    span[side] += found * BLOCK * (1 if side else -1)
                    self.advanced |= found > 0
                    if found < count:
                        failures = 1 if found else failures + 1
                        self.retry[side, span[side]] = (
                            failures, finished + min(8, 1 << min(3, failures - 1)))
                    if finished - started > .035:
                        self.batch_blocks = max(2, self.batch_blocks // 2)
                        self.next_read = finished + 2
                        break
                    if found == count and finished - started < .015:
                        self.batch_blocks = min(MAX_QUARTER_BATCH, self.batch_blocks * 2)
                    elif found == 0:
                        self.batch_blocks = min(self.batch_blocks, BATCH_BLOCKS)
                if attempted:
                    break
        merged = []
        for left, right in sorted(self.spans):
            if right <= prefix.offset:
                continue
            if merged and left <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], right)
            else:
                merged.append([left, right])
        # A filled gap can connect an already scanned interval to the prefix.
        # Consume it without issuing a second pass over those blocks.
        if merged and merged[0][0] <= prefix.offset:
            _, right = merged.pop(0)
            prefix.seconds = min(_track_time(track, right) for track in self.tracks)
            prefix.offset = right
        self.spans = merged
        boundaries = {(side, span[side]) for span in merged for side in (0, 1)}
        self.retry = {key: value for key, value in self.retry.items() if key in boundaries}
        bounds = tuple((a, b) for a, b in merged if a < b and a > prefix.offset)
        if bounds == self.last:
            return
        ranges = []
        for left, right in bounds:
            # Skip the sample straddling the left boundary and require a
            # fresh video sync point with audio available from that point.
            earliest = max(_track_time(track, left) for track in self.tracks)
            end = min(_track_time(track, right) for track in self.tracks)
            if end - earliest < 1:
                continue
            try:
                start = max(_seek_start(data, earliest + .1, sync_mode="next")[0]
                            for data in self.tables if data[0]) + .25
            except ValueError:
                continue
            if end >= start + 1:
                ranges.append((start, end))
        self.last, self.ranges = bounds, ranges


class MP4Prefix:
    def __init__(self, size, start, tracks):
        self.size = size
        self.tracks = tracks
        aligned = (start + BLOCK - 1) // BLOCK * BLOCK
        self.offset = aligned if aligned < size or start == aligned else start
        self.seconds = 0.0
        self.quarters = None
        self.scanning = True
        self.scan_blocks = 512

    @classmethod
    def detect(cls, file, size):
        # Cheap negative path for complete files. Only inspect the index if
        # a sample is entirely zero and lies inside the media data.
        index = None
        for part in (4, 6, 2, 7, 1):
            pos = size * part // 8 // BLOCK * BLOCK
            file.seek(pos)
            if any(file.read(128)):
                continue
            file.seek(pos)
            if file.read(BLOCK) != _ZERO:
                continue
            if index is None:
                index = _index(file, size)
                if not index:
                    return None
            if index[0] <= pos:
                return cls(size, *index)
        return None

    def advance(self, file, *, budget=.65, blocks=8192):
        # Limit both requests and wall time on network shares. Never start
        # again at zero when polling a previously discovered gap.
        deadline = time.monotonic() + budget
        pos = self.offset
        revisit_gap = not self.scanning
        self.scanning = True
        while blocks:
            if pos + BLOCK > self.size:
                remaining = self.size - pos
                if remaining:
                    file.seek(pos)
                    tail = file.read(remaining)
                    if len(tail) == remaining and any(tail):
                        pos = self.size
                self.scanning = False
                break
            spans = self.quarters.spans if self.quarters else ()
            boundary = min([self.size, *(left for left, _ in spans if left >= pos)])
            batch = 1 if revisit_gap else BATCH_BLOCKS
            count = min(blocks, batch, (boundary - pos) // BLOCK)
            revisit_gap = False
            if not count:
                break
            found = _read_blocks(file, pos, count)
            pos += found * BLOCK
            blocks -= count
            if found < count:
                self.scanning = False
                break
            if time.monotonic() >= deadline:
                break
        if pos != self.offset:
            times = (_track_time(track, pos) for track in self.tracks)
            self.seconds = min(t for t in times if t is not None)
            self.offset = pos


def inspect_mp4(path, size, prefix, *, playback_priority=False, expected=None):
    try:
        file, _ = open_verified(path, expected)
        with file:
            prefix = prefix or MP4Prefix.detect(file, size)
            if prefix:
                started = time.monotonic()
                deadline = started + .65
                # Start conservatively on shares. Slow mapped drives and mounted
                # filesystems also back off based on observed read latency.
                ceiling = 128 if str(path).startswith("\\\\") else 512
                # A remux is limited to the bytes verified when FFmpeg starts.
                # On a fast share, extend that first snapshot past the small
                # network probe instead of starting with a one-second fragment.
                before = prefix.offset
                if prefix.scanning and prefix.seconds > 0:
                    ceiling = 512
                blocks = min(prefix.scan_blocks, 64 if playback_priority else ceiling)
                prefix.advance(file, budget=.12 if playback_priority else .35, blocks=blocks)
                elapsed = time.monotonic() - started
                if (not playback_priority and prefix.scanning and prefix.offset > before
                        and prefix.seconds < 15 and elapsed < .10 and prefix.offset < size):
                    prefix.advance(file, budget=.25 - elapsed, blocks=1536)
                    elapsed = time.monotonic() - started
                if elapsed > .10:
                    prefix.scan_blocks = max(16, blocks // 2)
                elif elapsed < .035 and not playback_priority:
                    prefix.scan_blocks = min(ceiling, prefix.scan_blocks + 32)
                if prefix.offset < size and prefix.quarters is not False:
                    try:
                        if prefix.quarters is None:
                            prefix.quarters = QuarterScan(prefix)
                        extra = 0 if playback_priority else 2 * prefix.quarters.batch_blocks
                        prefix.quarters.advance(file, prefix, deadline, extra)
                    except (ValueError, IndexError, KeyError, StopIteration, struct.error, OverflowError):
                        # Unsupported seek tables must not invalidate the sequential scan.
                        prefix.quarters = False
            return prefix
    except (ValueError, IndexError, KeyError, struct.error):
        # Unsupported layout. Do not claim a time for a malformed index.
        return None
