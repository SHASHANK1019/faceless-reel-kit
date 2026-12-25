# faceless-reel-kit

A small Python CLI for faceless short-video creators. Give it a narration
track, a few images, and a storyboard of keyword beats — it assembles a
1080×1920 reel with big keyword typography, slow push-in movement and
loudness-normalised audio, checks that your visuals land on the narration,
and QC-checks the finished file before you post it.

Built for the daily-reel workflow: storyboard first, narration and visual
locked together, self-check before publishing.

## What it does

| Command | What you get |
| --- | --- |
| `assemble` | Reel MP4 from a JSON config: per-beat image + lead-in line + BIG keyword, zoompan push-in, optional ducked background music, loudnorm to −14 LUFS |
| `sync-check` | Compares storyboard beat start times against actual speech timings in your narration (via faster-whisper) and reports drift per beat |
| `qc` | Checks a finished MP4: duration, resolution, long black segments, audio silence/clipping |

No network access, no telemetry, no accounts. Everything runs locally.

## Requirements

- Python 3.10+
- [FFmpeg](https://ffmpeg.org/download.html) (`ffmpeg` and `ffprobe` on PATH)
- Optional, for `sync-check`: faster-whisper (see below)

## Install

```bash
pip install faceless-reel-kit            # core (FFmpeg only)
pip install "faceless-reel-kit[sync]"    # + narration sync checking
```

From source:

```bash
git clone https://github.com/SHASHANK1019/faceless-reel-kit.git
cd faceless-reel-kit
pip install -e ".[sync]"
```

## Quickstart

Generate the synthetic example assets, then build and check the reel:

```bash
python examples/make_assets.py
faceless-reel-kit assemble examples/reel.json -o reel.mp4
faceless-reel-kit qc reel.mp4
faceless-reel-kit sync-check examples/reel.json   # needs the [sync] extra
```

`assemble --dry-run` prints the exact FFmpeg command instead of running it,
so you can tweak it by hand.

## Config format

One JSON file per reel. Paths are relative to the config file.

```json
{
  "narration": "assets/narration.wav",
  "music": "assets/bed.mp3",
  "music_volume": 0.12,
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "keyword_size": 120,
  "loudness_lufs": -14,
  "beats": [
    {"image": "assets/beat1.png", "lead_in": "what if your dream",
     "keyword": "IS REAL?", "start": 0.0, "end": 3.0},
    {"image": "assets/beat2.png", "lead_in": "somewhere out there",
     "keyword": "ANOTHER YOU", "start": 3.0, "end": 6.0}
  ]
}
```

Each beat is one storyboard line: the image is shown from `start` to `end`
seconds with a slow push-in, the small `lead_in` line above one big
`keyword`. Keep beats matched to narration lines — one line, one visual —
and let `sync-check` verify the timing before you render the final.

## Why sync-check?

The most common faceless-reel mistake is narration running ahead of the
visual. `sync-check` transcribes your narration with word timestamps and
reports, per beat, how far the nearest speech start drifts from your
storyboard time. Fix the storyboard, not the render.

## Roadmap

- [ ] Word-level keyword punch-in timing from sync-check output
- [ ] Crossfade / whip-zoom beat transitions
- [ ] Thumbnail frame export (first-second cover)
- [ ] Batch mode: a folder of configs → a week of reels
- [ ] Hindi/Hinglish keyword font presets

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Small, focused changes with a test are easiest to merge.

## License

MIT — see [LICENSE](LICENSE). FFmpeg and faster-whisper are separate
projects with their own licenses; this kit only calls them.
