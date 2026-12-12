# Brief: the demo video (Hotragn's go, Fri 17:20 ET, conditional on the final review passing)

Up to 2 minutes. Real screen recordings of the running RxTwin product and real results only. Nothing staged, mocked or edited to look different from what the product does. Open-source tools only: Chrome driven by our own scripts for capture, an open-source TTS for the voice, HyperFrames and/or FFmpeg to compose. Narration written plainly, like an engineer explaining it to a colleague: no hype words, no self-praise, every number registered in docs/numbers.json. Stays private: the file is kept local (video/ is git-ignored) for Hotragn to review and upload himself.

## Prepare now, so it can be made fast after the review (due 18:45)

- **kg: the toolchain.** Install and test, with versions and licences recorded in team/STACK.md and THIRD_PARTY_NOTICES.md:
  - TTS: Piper (MIT) or Kokoro-82M (Apache-2.0) with one natural English voice whose model licence allows this use. Render a 10-second test line.
  - Capture: a script (tests/e2e or video/record.mjs with puppeteer-core) that drives the real page at 1920x1080, 30 fps, through a shot list and writes one clip per shot (CDP screencast or Chrome's own recording, with no cursor tricks). Serve the page with `make web` from a clean checkout.
  - Compose: HyperFrames (see the hyperframes skill) or FFmpeg: clips, voice, simple title and caption cards in the site's type, no music unless it is clearly licensed for reuse (CC0). Output H.264 MP4, 1920x1080, under 2:00.
  - Prove it end to end with a 15-second test video from today's site by 18:45.
- **research: the script.** About 260 words (2 minutes at a calm pace), in Hotragn's plain voice. Order: the systemic problem with the scale numbers; the two real disruptions; a live check in the browser (a judge's own drug or plant); the path and the hash; the eval result told straight (v1 as published, then v2 on new questions); how to try it. Every number from docs/numbers.json. Draft in video/script.md by 18:45, final after the v2 numbers land.
- **qa: the shot list as code**, matching the script line by line, recorded after the design freeze (18:30) and the final review, against the final build.

## Make it (19:35 to 20:30, after the CTO's final review passes)
- Record the shots, render the voice, compose, check the length, watch it end to end, and check every number on screen against docs/numbers.json. ui composes with the CTO reviewing. Hand to Hotragn by 20:30 with the script, the source clips and the exact commands that made it.

## The moments to show (Hotragn, Fri 19:06 ET: one memorable moment per judging criterion, plain narration)
1. Relate and connected context: on /app/, the Fenwal answer, then Copy relate command run in a terminal beside the page: the same rows and the same row hash from the native CLI as from Relate WebAssembly in the tab.
2. Creativity: Explore this path, then Previous label change and Next label change: the path redraws with the labels in force each day (version 6 to version 7 of the 1000 mL label). Then Take a plant offline: the products that break, and the rollback.
3. Usefulness: Whole list with Rocky Mount's letter, checked in one step against the tornado date.
4. Functionality: the scale numbers computed live on / with their hash; one agent answer over MCP (the recorded run or a live call), with its path.
5. Documentation and reproducibility: one terminal shot of `make numbers` passing, and the frozen pre-registration (commit and hash) next to the results, v1 as published and v2 on new questions.
Narration says what is on screen, plainly, with registered numbers. No adjectives about the product.
