"""Decode both streams and check delivery duration and frame count."""

import json
import subprocess
import sys
from pathlib import Path

movie = Path(sys.argv[1] if len(sys.argv) > 1 else "web/august.mp4")
probe = json.loads(
    subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(movie)]
    )
)
video = next(s for s in probe["streams"] if s["codec_type"] == "video")
audio = next(s for s in probe["streams"] if s["codec_type"] == "audio")
for track in [video, audio]:
    print(track["codec_name"], track["duration"], track["nb_frames"])
    assert abs(float(track["duration"]) - 212) < 1 / 24
assert video["r_frame_rate"] == "24/1" and int(video["nb_frames"]) == 5088
assert audio["codec_name"] == "aac" and int(audio["channels"]) == 2
assert video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p"
assert (video["width"], video["height"]) == (
    (1280, 720) if movie.name == "summer.mp4" else (1920, 1080)
)
assert len(Path("lyrics.txt").read_text().splitlines()) == 55
# Fail on undecodable frames; print a compact contact sheet for visual review.
subprocess.run(
    [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(movie),
        "-map",
        "0:v",
        "-vf",
        "fps=1/2,scale=128:72,tile=11x10",
        "-frames:v",
        "1",
        "-q:v",
        "2",
        "/tmp/contact.jpg",
        "-map",
        "0:a",
        "-f",
        "null",
        "-",
    ],
    check=True,
)
print("See /tmp/contact.jpg")
