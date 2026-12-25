"""Core helpers: config loading, FFmpeg assembly, sync check, and QC.

Everything here shells out to FFmpeg/ffprobe (required) and optionally uses
faster-whisper for narration timing checks. No network access, no telemetry.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


class ReelKitError(RuntimeError):
    """Raised for user-facing errors (missing tools, bad config, failed render)."""


@dataclass
class Beat:
    """One storyboard beat: an image shown while a keyword is on screen."""

    image: str
    keyword: str
    start: float
    end: float
    lead_in: str = ""

    @property
    def duration(self) -> float:
        return max(0.1, self.end - self.start)


@dataclass
class ReelConfig:
    narration: str
    beats: list[Beat]
    width: int = 1080
    height: int = 1920
    fps: int = 30
    font: str = ""  # path to a .ttf; empty = auto-detect a system font
    keyword_size: int = 110
    lead_in_size: int = 44
    music: str = ""  # optional background music file, ducked under narration
    music_volume: float = 0.12
    loudness_lufs: float = -14.0
    base_dir: Path = field(default_factory=lambda: Path("."))

    def resolve(self, path: str) -> Path:
        p = Path(path)
        return p if p.is_absolute() else (self.base_dir / p)


def load_config(path: str | Path) -> ReelConfig:
    path = Path(path)
    if not path.exists():
        raise ReelKitError(f"Config file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ReelKitError(f"Config is not valid JSON: {exc}") from exc
    if "narration" not in data or "beats" not in data:
        raise ReelKitError("Config needs 'narration' and 'beats' keys.")
    beats = []
    for i, raw in enumerate(data["beats"]):
        try:
            beats.append(
                Beat(
                    image=raw["image"],
                    keyword=raw["keyword"],
                    start=float(raw["start"]),
                    end=float(raw["end"]),
                    lead_in=raw.get("lead_in", ""),
                )
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ReelKitError(f"Beat {i} is malformed: {raw!r}") from exc
    if not beats:
        raise ReelKitError("Config has no beats.")
    known = {f for f in ReelConfig.__dataclass_fields__} - {"beats", "narration", "base_dir"}
    extra = {k: v for k, v in data.items() if k in known}
    return ReelConfig(
        narration=data["narration"], beats=beats, base_dir=path.parent, **extra
    )


def require_tool(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise ReelKitError(
            f"'{name}' not found on PATH. Install FFmpeg first: https://ffmpeg.org/download.html"
        )
    return found


_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def find_font(explicit: str = "") -> str:
    if explicit:
        if not Path(explicit).exists():
            raise ReelKitError(f"Font file not found: {explicit}")
        return explicit
    for candidate in _FONT_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    raise ReelKitError(
        "No bold system font found. Set 'font' in your config to a .ttf path."
    )


def _escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("%", "\\%")
    )


def build_ffmpeg_command(config: ReelConfig, output: str | Path) -> list[str]:
    """Build (but do not run) the FFmpeg command that assembles the reel."""
    ffmpeg = require_tool("ffmpeg")
    font = find_font(config.font)
    narration = config.resolve(config.narration)
    if not narration.exists():
        raise ReelKitError(f"Narration audio not found: {narration}")

    cmd = [ffmpeg, "-y"]
    for beat in config.beats:
        image = config.resolve(beat.image)
        if not image.exists():
            raise ReelKitError(f"Beat image not found: {image}")
        cmd += ["-loop", "1", "-t", f"{beat.duration:.3f}", "-i", str(image)]
    cmd += ["-i", str(narration)]
    narration_idx = len(config.beats)
    music_idx = None
    if config.music:
        music = config.resolve(config.music)
        if not music.exists():
            raise ReelKitError(f"Music file not found: {music}")
        cmd += ["-i", str(music)]
        music_idx = narration_idx + 1

    filters: list[str] = []
    for i, beat in enumerate(config.beats):
        frames = max(1, round(beat.duration * config.fps))
        # Slow push-in (zoompan) so stills feel alive; scale up first to
        # avoid zoompan jitter, then crop back to the target size.
        chain = (
            f"[{i}:v]scale={config.width * 2}:{config.height * 2}:"
            f"force_original_aspect_ratio=increase,"
            f"crop={config.width * 2}:{config.height * 2},"
            f"zoompan=z='min(zoom+0.0008,1.12)':d={frames}:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"s={config.width}x{config.height}:fps={config.fps},setsar=1"
        )
        if beat.lead_in:
            chain += (
                f",drawtext=fontfile='{font}':text='{_escape_drawtext(beat.lead_in.upper())}':"
                f"fontsize={config.lead_in_size}:fontcolor=white@0.85:"
                f"x=(w-text_w)/2:y=h*0.62:shadowcolor=black@0.6:shadowx=2:shadowy=2"
            )
        chain += (
            f",drawtext=fontfile='{font}':text='{_escape_drawtext(beat.keyword.upper())}':"
            f"fontsize={config.keyword_size}:fontcolor=white:"
            f"x=(w-text_w)/2:y=h*0.66:shadowcolor=black@0.7:shadowx=3:shadowy=3"
            f"[v{i}]"
        )
        filters.append(chain)

    concat_inputs = "".join(f"[v{i}]" for i in range(len(config.beats)))
    filters.append(f"{concat_inputs}concat=n={len(config.beats)}:v=1:a=0[vout]")

    if music_idx is not None:
        filters.append(
            f"[{music_idx}:a]volume={config.music_volume}[bg];"
            f"[{narration_idx}:a][bg]amix=inputs=2:duration=first:normalize=0,"
            f"loudnorm=I={config.loudness_lufs}:TP=-1.5:LRA=11[aout]"
        )
    else:
        filters.append(
            f"[{narration_idx}:a]loudnorm=I={config.loudness_lufs}:TP=-1.5:LRA=11[aout]"
        )

    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(config.fps),
        "-c:a", "aac", "-b:a", "160k",
        "-shortest", str(output),
    ]
    return cmd


def assemble(config: ReelConfig, output: str | Path, dry_run: bool = False) -> list[str]:
    cmd = build_ffmpeg_command(config, output)
    if dry_run:
        return cmd
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        tail = "\n".join(result.stderr.strip().splitlines()[-15:])
        raise ReelKitError(f"FFmpeg failed:\n{tail}")
    if not Path(output).exists():
        raise ReelKitError("FFmpeg finished but the output file is missing.")
    return cmd


def probe(path: str | Path) -> dict:
    ffprobe = require_tool("ffprobe")
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_format", "-show_streams",
         "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise ReelKitError(f"ffprobe failed for {path}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def qc(path: str | Path, expect_width: int = 1080, expect_height: int = 1920) -> dict:
    """Check duration, resolution, black frames and audio levels."""
    ffmpeg = require_tool("ffmpeg")
    info = probe(path)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    report: dict = {
        "file": str(path),
        "duration_s": round(float(info["format"].get("duration", 0)), 2),
        "width": video.get("width") if video else None,
        "height": video.get("height") if video else None,
        "has_audio": audio is not None,
        "checks": {},
    }
    report["checks"]["resolution"] = (
        report["width"] == expect_width and report["height"] == expect_height
    )
    report["checks"]["has_audio"] = report["has_audio"]
    report["checks"]["duration_positive"] = report["duration_s"] > 0

    black = subprocess.run(
        [ffmpeg, "-i", str(path), "-vf", "blackdetect=d=0.5:pix_th=0.10",
         "-an", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    black_segments = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", black.stderr)
    report["black_segments"] = [
        {"start": float(a), "end": float(b)} for a, b in black_segments
    ]
    report["checks"]["no_long_black"] = len(black_segments) == 0

    if audio:
        vol = subprocess.run(
            [ffmpeg, "-i", str(path), "-af", "volumedetect", "-vn", "-f", "null", "-"],
            capture_output=True, text=True,
        )
        mean = re.search(r"mean_volume:\s*(-?[\d.]+) dB", vol.stderr)
        peak = re.search(r"max_volume:\s*(-?[\d.]+) dB", vol.stderr)
        report["mean_volume_db"] = float(mean.group(1)) if mean else None
        report["max_volume_db"] = float(peak.group(1)) if peak else None
        report["checks"]["audio_not_silent"] = (
            report["mean_volume_db"] is not None and report["mean_volume_db"] > -40
        )
        report["checks"]["audio_not_clipping"] = (
            report["max_volume_db"] is not None and report["max_volume_db"] <= -0.5
        )
    report["passed"] = all(report["checks"].values())
    return report


def sync_check(
    config: ReelConfig, model_size: str = "base", tolerance: float = 0.6
) -> dict:
    """Compare storyboard beat starts with actual narration segment starts.

    Uses faster-whisper when installed; otherwise returns a clear
    'unavailable' report instead of failing, so the rest of the kit
    still works on a plain FFmpeg install.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {
            "available": False,
            "reason": "faster-whisper not installed. "
                      "Install the extra: pip install 'faceless-reel-kit[sync]'",
            "beats": [
                {"keyword": b.keyword, "storyboard_start": b.start}
                for b in config.beats
            ],
        }

    narration = config.resolve(config.narration)
    if not narration.exists():
        raise ReelKitError(f"Narration audio not found: {narration}")

    # Decode to raw float32 with FFmpeg first: some faster-whisper builds
    # ship a broken internal decoder, and this path works everywhere.
    ffmpeg = require_tool("ffmpeg")
    decoded = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(narration),
         "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
        capture_output=True,
    )
    if decoded.returncode != 0 or not decoded.stdout:
        raise ReelKitError("Could not decode narration audio with FFmpeg.")
    try:
        import numpy as np

        audio = np.frombuffer(decoded.stdout, dtype=np.float32)
    except ImportError:
        audio = str(narration)  # let faster-whisper decode it itself

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _info = model.transcribe(audio, word_timestamps=True)
    heard = [
        {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
        for s in segments
    ]

    beats = []
    for beat in config.beats:
        nearest = min(heard, key=lambda s: abs(s["start"] - beat.start), default=None)
        drift = round(nearest["start"] - beat.start, 2) if nearest else None
        beats.append(
            {
                "keyword": beat.keyword,
                "storyboard_start": beat.start,
                "nearest_speech_start": nearest["start"] if nearest else None,
                "drift_s": drift,
                "within_tolerance": drift is not None and abs(drift) <= tolerance,
            }
        )
    return {
        "available": True,
        "model": model_size,
        "tolerance_s": tolerance,
        "segments": heard,
        "beats": beats,
        "passed": all(b["within_tolerance"] for b in beats) if beats else False,
    }
