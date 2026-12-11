// Record the real RxTwin page, one MP4 clip per shot, at 1920x1080 and 30 fps.
//
//   node scripts/video/record.mjs <base-url> <shots.json> <out-dir>
//
// Chrome is driven by puppeteer-core (tests/e2e/node_modules). Frames come from Chrome's own screencast over CDP
// (Page.startScreencast), each with Chrome's timestamp; FFmpeg's concat demuxer gives every frame its real duration
// and writes H.264 at a constant 30 fps, so a clip runs in real time. (puppeteer's page.screencast() reads its frames
// at FFmpeg's default 25 fps and drops idle time, so it is not used.) No cursor is drawn and nothing on the page is
// changed: the clips show what the page does. Serve the page first, from a clean checkout,
// with `make web` (or `make serve`).
//
// shots.json is a list of shots: {"name": "first-screen", "url": "", "ready": "<css selector>", "steps": [...]}. A shot
// starts recording once its page has loaded and, if given, the "ready" selector exists. Steps, in order:
//   {"wait": "<css selector>"}             wait until it exists (up to 60 s)
//   {"click": "<css selector>"}            click it
//   {"type": ["<css selector>", "text"]}   type into it, 60 ms a key
//   {"scroll": "<css selector>"}           scroll it into view, smoothly
//   {"hold": 2.5}                          keep recording for that many seconds
import { createRequire } from 'node:module';
import { mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const require = createRequire(path.join(ROOT, 'tests', 'e2e', 'package.json'));
const puppeteer = require('puppeteer-core');

const [base, shotsFile, outDir] = process.argv.slice(2);
if (!base || !shotsFile || !outDir) {
  console.error('usage: node scripts/video/record.mjs <base-url> <shots.json> <out-dir>');
  process.exit(2);
}
const CHROME = process.env.CHROME || ['/usr/bin/google-chrome', '/usr/bin/chromium'].find((p) => {
  try { readFileSync(p); return true; } catch { return false; }
});
const shots = JSON.parse(readFileSync(shotsFile, 'utf8'));
mkdirSync(outDir, { recursive: true });

const sleep = (s) => new Promise((r) => setTimeout(r, s * 1000));
const browser = await puppeteer.launch({
  executablePath: CHROME, headless: true,
  args: ['--window-size=1920,1080', '--hide-scrollbars', '--force-device-scale-factor=1'],
  defaultViewport: { width: 1920, height: 1080, deviceScaleFactor: 1 },
});
try {
  for (const shot of shots) {
    const page = await browser.newPage();
    await page.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: shot.scheme || 'light' }]);
    await page.goto(new URL(shot.url || '', base).href, { waitUntil: 'networkidle0', timeout: 120000 });
    if (shot.ready) await page.waitForSelector(shot.ready, { timeout: 120000 });  // start recording once this exists
    const file = path.join(outDir, `${shot.name}.mp4`);
    const frames = [];
    const client = await page.createCDPSession();
    client.on('Page.screencastFrame', async (f) => {
      frames.push({ ts: f.metadata.timestamp, data: f.data });
      await client.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
    });
    await client.send('Page.startScreencast', { format: 'png', maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
    const t0 = Date.now();
    for (const step of shot.steps || []) {
      if (step.wait) await page.waitForSelector(step.wait, { timeout: 60000 });
      else if (step.click) await page.click(step.click);
      else if (step.type) await page.type(step.type[0], step.type[1], { delay: 60 });
      else if (step.scroll) await page.$eval(step.scroll, (e) => e.scrollIntoView({ behavior: 'smooth', block: 'center' }));
      else if (step.hold) await sleep(step.hold);
    }
    const end = Date.now() / 1000;
    await client.send('Page.stopScreencast');
    await sleep(0.2);
    const tmp = path.join(outDir, `.${shot.name}.frames`);
    rmSync(tmp, { recursive: true, force: true });
    mkdirSync(tmp, { recursive: true });
    // Chrome sends a frame only when the screen changes: the first frame stands for the time before it.
    if (frames.length) frames[0].ts = Math.min(frames[0].ts, t0 / 1000);
    const list = [];
    frames.forEach((f, i) => {
      const name = `${String(i).padStart(5, '0')}.png`;
      writeFileSync(path.join(tmp, name), Buffer.from(f.data, 'base64'));
      const next = i + 1 < frames.length ? frames[i + 1].ts : end;
      list.push(`file '${name}'`, `duration ${Math.max(next - f.ts, 0.001).toFixed(4)}`);
    });
    list.push(`file '${String(frames.length - 1).padStart(5, '0')}.png'`);
    writeFileSync(path.join(tmp, 'list.txt'), list.join('\n') + '\n');
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(tmp, 'list.txt'),
      '-vf', 'fps=30,scale=1920:1080:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
      '-r', '30', file]);
    rmSync(tmp, { recursive: true, force: true });
    console.log(`${file}: ${frames.length} frames, ${(end - t0 / 1000).toFixed(1)} s of page time`);
    await page.close();
  }
} finally {
  await browser.close();
}
