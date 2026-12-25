import json
import shutil
import subprocess
from pathlib import Path

import pytest

from faceless_reel_kit.core import (
    ReelKitError,
    build_ffmpeg_command,
    load_config,
    qc,
)

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "reel.json"
HAS_FFMPEG = shutil.which("ffmpeg") is not None


def test_load_example_config():
    config = load_config(EXAMPLE)
    assert len(config.beats) == 3
    assert config.beats[0].keyword == "IS REAL?"
    assert config.width == 1080 and config.height == 1920


def test_missing_config_raises(tmp_path):
    with pytest.raises(ReelKitError):
        load_config(tmp_path / "nope.json")


def test_malformed_beat_raises(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"narration": "a.wav", "beats": [{"image": "x.png"}]}))
    with pytest.raises(ReelKitError):
        load_config(bad)


@pytest.mark.skipif(not HAS_FFMPEG, reason="ffmpeg not installed")
def test_build_command_shape():
    config = load_config(EXAMPLE)
    cmd = build_ffmpeg_command(config, "out.mp4")
    joined = " ".join(cmd)
    assert "zoompan" in joined
    assert "drawtext" in joined
    assert "loudnorm=I=-14" in joined
    assert cmd[-1] == "out.mp4"


@pytest.mark.skipif(not HAS_FFMPEG, reason="ffmpeg not installed")
def test_qc_on_generated_clip(tmp_path):
    clip = tmp_path / "clip.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "color=c=0x223366:s=1080x1920:r=30:d=2",
            "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=44100",
            "-af", "volume=0.2", "-t", "2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            "-shortest", str(clip),
        ],
        check=True,
    )
    report = qc(clip)
    assert report["width"] == 1080 and report["height"] == 1920
    assert report["checks"]["resolution"]
    assert report["checks"]["has_audio"]
    assert report["duration_s"] > 0
