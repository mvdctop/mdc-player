"""Generate demo.mkv in the working directory and check both remuxed tracks."""
import subprocess
import tempfile
from itertools import pairwise
from pathlib import Path

from mdc_player.probe import copy_command, playback_keyframe, probe_playback


def run(*args):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", *args])


def video_packets(path):
    return run("-i", path, "-map", "0:v", "-c:v", "copy", "-f", "h264", "pipe:1")


source = Path("demo.mkv")
with tempfile.TemporaryDirectory() as folder:
    chapters = Path(folder) / "chapters.txt"
    chapters.write_text(""";FFMETADATA1
[CHAPTER]
TIMEBASE=1/1000
START=0
END=6500
title=First
[CHAPTER]
TIMEBASE=1/1000
START=6500
END=16000
title=Second
""", encoding="utf8")
    run("-n", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24",
        "-f", "lavfi", "-i", "sine=frequency=440", "-f", "lavfi", "-i", "sine=frequency=880",
        "-i", chapters, "-map", "0:v", "-map", "1:a", "-map", "2:a", "-map_chapters", "3",
        "-t", "16", "-g", "48", "-c:v", "libx264", "-c:a:0", "aac", "-c:a:1", "ac3", source)
    info = probe_playback(source)
    assert [t["codec"] for t in info["audio"]] == ["aac", "ac3"]
    assert info["chapters"][1]["start"] == 6.5
    assert abs(playback_keyframe(source, info, 11.25) - 10) < 0.1
    original = video_packets(source)
    for index in (1, 2):
        out = Path(folder) / f"audio{index}.mp4"
        out.write_bytes(subprocess.check_output(copy_command(source, info, index, 0)))
        assert video_packets(out) == original
        tracks = probe_playback(out)["audio"]
        assert len(tracks) == 1 and tracks[0]["codec"] == "aac"
        samples = run("-ss", "1", "-i", out, "-t", "1", "-ac", "1", "-ar", "8000", "-f", "u8", "pipe:1")
        hz = sum(a < 128 <= b for a, b in pairwise(samples))
        assert abs(hz - 440 * index) < 5
        print("Identical H.264 payload, AAC tone", hz, "Hz")
