import fs from 'fs';
import path from 'path';
import { spawn, execSync } from 'child_process';
import puppeteer from 'puppeteer-core';

const EP_DIR = process.cwd();
const SCENE_URL = 'file:///' + path.join(EP_DIR, 'scene_ios.html').replace(/\\/g, '/');

function findChrome() {
  const candidates = [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
  ];
  for (const p of candidates) if (fs.existsSync(p)) return p;
  throw new Error('No Chrome/Edge found');
}

function findFfmpeg() {
  return execSync('python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"', { encoding: 'utf8' }).trim();
}

async function main() {
  const isPreview = process.argv.includes('--preview');
  const browser = await puppeteer.launch({
    executablePath: findChrome(),
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--window-size=1080,1920', '--force-device-scale-factor=1']
  });

  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
  await page.goto(SCENE_URL, { waitUntil: 'networkidle0' });
  const cdp = await page.target().createCDPSession();

  if (isPreview) {
    const outDir = path.join(EP_DIR, 'ui_samples');
    fs.mkdirSync(outDir, { recursive: true });
    // 3 key UI states: Light WeChat 23:00 list, Light AI Data Card, Light WeChat Keyboard + Reply
    const samples = [
      { t: 26.8, name: 'v2_1_pinyin_jumao.png' },
      { t: 41.0, name: 'v2_2_ai_stop.png' },
      { t: 55.6, name: 'v2_3_netease_decode.png' }
    ];
    for (const s of samples) {
      await page.evaluate((sec) => window.renderAt(sec), s.t);
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
      const outPath = path.join(outDir, s.name);
      fs.writeFileSync(outPath, Buffer.from(data, 'base64'));
      console.log('Saved sample:', outPath);
    }
    await browser.close();
    return;
  }

  const fps = 30;
  const duration = 62.0;
  const totalFrames = Math.round(duration * fps);
  const outVideo = path.join(EP_DIR, '23点准时晚安_第1集_v2高能版.mp4');
  const audioPath = path.join(EP_DIR, 'ep01_soundtrack.wav');

  console.log(`Rendering ${totalFrames} frames (1080x1920 @ ${fps}fps) to ${outVideo}...`);
  const ff = spawn(findFfmpeg(), [
    '-y',
    '-f', 'image2pipe', '-vcodec', 'mjpeg', '-r', String(fps), '-i', '-',
    '-i', audioPath,
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart',
    outVideo
  ], { stdio: ['pipe', 'inherit', 'pipe'] });

  let ffErr = '';
  ff.stderr.on('data', (d) => { ffErr += d.toString(); });
  const t0 = Date.now();
  for (let i = 0; i < totalFrames; i++) {
    await page.evaluate((sec) => window.renderAt(sec), i / fps);
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 92 });
    const buf = Buffer.from(data, 'base64');
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if ((i + 1) % 300 === 0 || i === totalFrames - 1) {
      console.log(`Progress: ${i + 1}/${totalFrames} (${(((i+1)/totalFrames)*100).toFixed(1)}%) - ${((Date.now()-t0)/1000).toFixed(1)}s`);
    }
  }
  ff.stdin.end();
  await new Promise((resolve, reject) => {
    ff.on('close', (code) => code === 0 ? resolve() : reject(new Error(ffErr.slice(-800))));
  });
  await browser.close();
  console.log('ALL DONE:', outVideo);
}

main().catch((e) => { console.error(e); process.exit(1); });
