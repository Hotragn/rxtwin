# Video toolchain

Scripts to record the real RxTwin page, voice a script with an open model and compose an MP4, all on one machine. Everything they write goes into `video/`, which git ignores. Nothing here is published; Hotragn reviews and uploads the video himself (team/briefs/video.md).

## Setup, once

```
python3 -m venv video/.venv
video/.venv/bin/pip install kokoro-onnx==0.4.9 soundfile==0.14.0
mkdir -p video/models && cd video/models
gh release download model-files-v1.0 -R thewh1teagle/kokoro-onnx -p kokoro-v1.0.onnx -p voices-v1.0.bin
sha256sum kokoro-v1.0.onnx voices-v1.0.bin
# 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5  kokoro-v1.0.onnx  (325,532,387 bytes)
# bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d  voices-v1.0.bin   (28,214,398 bytes)
```

Capture also needs Chrome, FFmpeg and `npm ci --prefix tests/e2e` (puppeteer-core).

## The three steps

1. **Record.** Serve the page from a clean checkout (`make web`, or `python3 -m http.server` in a clone's `web/`), then
   `node scripts/video/record.mjs http://127.0.0.1:8000/ shots.json video/clips`.
   One H.264 clip per shot at 1920x1080 and a constant 30 fps. Frames are Chrome's own screencast frames, each held for its real duration, so a clip runs in real time. No cursor is drawn and the page is not changed. A shot's `ready` selector delays recording until the page is ready (for example the live engine: `[data-qa="engine"][data-mode="live"]`).
2. **Voice.** `video/.venv/bin/python scripts/video/tts.py --script video/script.md --out video/voice/` writes one WAV per paragraph (`--text` for one line). Voice `am_michael` by default, 24 kHz, local, no network.
3. **Compose.** `bash scripts/video/compose.sh out.mp4 voice.wav "Title" "Subtitle" clip1.mp4:7.5 clip2.mp4:5`. A title card in Public Sans, the clips cut to length and joined unchanged, the voice from 0.5 s. H.264 High, 1920x1080, 30 fps, yuv420p, AAC 48 kHz.

## The 15-second test (Friday 18:25 ET)

```
node scripts/video/record.mjs http://127.0.0.1:<port>/ video/test/shots.json video/test/clips   # a clean clone of 14979bd
video/.venv/bin/python scripts/video/tts.py --text "This is a fifteen second test of the video toolchain. ..." --out video/test/voice.wav
bash scripts/video/compose.sh video/test/toolchain-test.mp4 video/test/voice.wav "RxTwin" "Toolchain test, not the demo" \
  video/test/clips/01-first-screen.mp4:7.5 video/test/clips/02-explorer.mp4:5
# codec_name=h264|width=1920|height=1080|r_frame_rate=30/1
# codec_name=aac|sample_rate=48000
# duration=15.000000
```

The test recorded from the first page load, so the first screen still shows the engine starting ("Building the graph in this tab"). The `ready` selector was added after it for the real shots.

## Versions and licences

| Tool | Version | Licence | Ships in the repo or site? |
|---|---|---|---|
| Kokoro-82M voice model (hexgrad/Kokoro-82M), ONNX export `kokoro-v1.0.onnx` and `voices-v1.0.bin` | v1.0 | Apache-2.0 (model card on Hugging Face) | No. Downloaded into `video/models/` |
| kokoro-onnx | 0.4.9 | MIT (its GitHub repository) | No |
| onnxruntime | 1.32.0 | MIT | No |
| espeakng-loader, which bundles libespeak-ng 1.52.0 | 0.2.4 | MIT for the loader; espeak-ng itself is GPL-3.0-or-later | No. Used locally to turn text into phonemes |
| phonemizer-fork | 3.3.2 | GPL-3.0 | No. Used locally |
| soundfile | 0.14.0 | BSD-3-Clause | No |
| FFmpeg (Debian 13 package) | 7.1.5 | LGPL-2.1-or-later with GPL parts (libx264 is GPL-2.0-or-later) | No. Used locally to encode |
| Google Chrome | 156.0.8078.47 | Google Chrome Terms of Service | No. Used locally to render the page |
| puppeteer-core | 24.43.1 | Apache-2.0 | No (test dependency in tests/e2e) |

The GPL tools run on this machine to make the audio and the video file. None of their code is in the repository, the site or the image, and the files they produce are not covered by their licences. No music is used.
