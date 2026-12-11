"""Narration audio with Kokoro-82M (Apache-2.0 weights) through kokoro-onnx (MIT). Runs locally, no network.

    video/.venv/bin/python scripts/video/tts.py --text "One line." --out video/voice/test.wav [--voice am_michael]
    video/.venv/bin/python scripts/video/tts.py --script video/script.md --out video/voice/   (one wav per paragraph)

Setup (once, see scripts/video/README.md): python3 -m venv video/.venv; video/.venv/bin/pip install kokoro-onnx==0.4.9
soundfile; model files kokoro-v1.0.onnx and voices-v1.0.bin from the thewh1teagle/kokoro-onnx release model-files-v1.0
into video/models/.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "video" / "models"


def paragraphs(md: str) -> list[str]:
    """Plain paragraphs of a script file: headings, comments and blank lines dropped."""
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    out = []
    for block in re.split(r"\n\s*\n", md):
        lines = [l.strip() for l in block.splitlines() if l.strip() and not l.lstrip().startswith("#")]
        if lines:
            out.append(" ".join(lines))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--text")
    ap.add_argument("--script")
    ap.add_argument("--out", required=True)
    ap.add_argument("--voice", default="am_michael")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args(argv)
    k = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    lines = [a.text] if a.text else paragraphs(Path(a.script).read_text())
    out = Path(a.out)
    for i, line in enumerate(lines, 1):
        path = out if a.text else out / f"{i:02d}.wav"
        path.parent.mkdir(parents=True, exist_ok=True)
        samples, rate = k.create(line, voice=a.voice, speed=a.speed, lang="en-us")
        sf.write(path, samples, rate)
        print(f"{path}: {len(samples) / rate:.1f} s, {rate} Hz, voice {a.voice}")


if __name__ == "__main__":
    main()
