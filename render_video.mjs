import fs from 'fs';
import path from 'path';
import { spawn, execSync } from 'child_process';
import puppeteer from 'puppeteer-core';

const PROJECT_DIR = process.cwd();
const SCENE_URL = 'file:///' + path.join(PROJECT_DIR, 'scene.html').replace(/\\/g, '/');
const TIMELINE = JSON.parse(fs.readFileSync(path.join(PROJECT_DIR, 'timeline.json'), 'utf8'));

function findChrome() {
  const candidates = [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe'
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  throw new Error('No Chrome/Edge executable found');
}

function findFfmpeg() {
  const out = execSync('python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"', { encoding: 'utf8' });
  return out.trim();
}

async function main() {
  const isPreview = process.argv.includes('--preview');
  const chromePath = findChrome();
  const browser = await puppeteer.launch({
    executablePath: chromePath,
    headless: 'new',
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--window-size=1920,1080',
      '--force-device-scale-factor=1'
    ]
  });

  const page = await browser.newPage();
  await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
  await page.goto(SCENE_URL, { waitUntil: 'networkidle0' });
  const cdp = await page.target().createCDPSession();

  if (isPreview) {
    const previewDir = path.join(PROJECT_DIR, 'previews');
    fs.mkdirSync(previewDir, { recursive: true });
    const sampleTimes = [18.5, 46.5, 73.2, 112.0, 138.0, 156.5];
    for (const t of sampleTimes) {
      await page.evaluate((sec) => window.renderAt(sec), t);
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
      const out = path.join(previewDir, `frame_${String(Math.round(t)).padStart(3, '0')}s.png`);
      fs.writeFileSync(out, Buffer.from(data, 'base64'));
      console.log('Saved preview:', out);
    }
    await browser.close();
    return;
  }

  const ffmpegPath = findFfmpeg();
  const fps = TIMELINE.fps;
  const totalFrames = Math.round(TIMELINE.duration * fps);
  const outVideo = path.join(PROJECT_DIR, '顺手帮了个忙_成品.mp4');
  const audioPath = path.join(PROJECT_DIR, 'soundtrack.wav');

  console.log(`Rendering ${totalFrames} frames (${TIMELINE.duration}s @ ${fps}fps) to ${outVideo}...`);

  const ff = spawn(ffmpegPath, [
    '-y',
    '-f', 'image2pipe',
    '-vcodec', 'mjpeg',
    '-r', String(fps),
    '-i', '-',
    '-i', audioPath,
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '18',
    '-pix_fmt', 'yuv420p',
    '-c:a', 'aac',
    '-b:a', '192k',
    '-shortest',
    '-movflags', '+faststart',
    outVideo
  ], { stdio: ['pipe', 'inherit', 'pipe'] });

  let ffErr = '';
  ff.stderr.on('data', (d) => { ffErr += d.toString(); });

  const t0 = Date.now();
  for (let i = 0; i < totalFrames; i++) {
    const sec = i / fps;
    await page.evaluate((s) => window.renderAt(s), sec);
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 92 });
    const buf = Buffer.from(data, 'base64');
    if (!ff.stdin.write(buf)) {
      await new Promise((resolve) => ff.stdin.once('drain', resolve));
    }
    if ((i + 1) % 300 === 0 || i === totalFrames - 1) {
      const elapsed = ((Date.now() - t0) / 1000).toFixed(1);
      const pct = (((i + 1) / totalFrames) * 100).toFixed(1);
      console.log(`Progress: ${i + 1}/${totalFrames} (${pct}%) - ${elapsed}s elapsed`);
    }
  }

  ff.stdin.end();
  await new Promise((resolve, reject) => {
    ff.on('close', (code) => {
      if (code === 0) resolve();
      else reject(new Error(`ffmpeg exited with code ${code}:\n${ffErr.slice(-800)}`));
    });
  });

  await browser.close();
  console.log('ALL DONE! Output:', outVideo);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
