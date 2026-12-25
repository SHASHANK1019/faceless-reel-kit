"""Generate the synthetic example assets (gradient images + tone narration).

Run once before the quickstart:  python examples/make_assets.py
Uses only FFmpeg, so the example works on a plain install.
"""

import subprocess
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"
ASSETS.mkdir(exist_ok=True)

GRADIENTS = [
    ("beat1.png", "0x0b1026", "0x1d2a5e"),
    ("beat2.png", "0x12081f", "0x3a1454"),
    ("beat3.png", "0x04141c", "0x0d3a4a"),
]

for name, top, bottom in GRADIENTS:
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi",
            "-i", f"gradients=s=1080x1920:c0={top}:c1={bottom}:x0=540:y0=0:x1=540:y1=1920",
            "-frames:v", "1", str(ASSETS / name),
        ],
        check=True,
    )

# 9 seconds of soft tone "narration" in three phrases with pauses,
# so sync-check has something to measure even without a voice recording.
subprocess.run(
    [
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", "sine=frequency=196:sample_rate=44100",
        "-af",
        "volume='if(between(t,0.2,2.6)+between(t,3.2,5.6)+between(t,6.2,8.6),0.25,0)':eval=frame,"
        "afade=t=out:st=8.6:d=0.4",
        "-t", "9", str(ASSETS / "narration.wav"),
    ],
    check=True,
)
print(f"Example assets written to {ASSETS}")
