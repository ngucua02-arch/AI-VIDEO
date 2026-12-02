import fs from 'fs';
import path from 'path';
import { spawn, execSync } from 'child_process';
import puppeteer from 'puppeteer-core';

const EP_DIR = process.cwd();
const SCENE_URL = 'file:///' + path.join(EP_DIR, 'scene_ep03.html').replace(/\\/g, '/');

function findChrome() {
  for (const p of [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
  ]) if (fs.existsSync(p)) return p;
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
    const outDir = path.join(EP_DIR, 'previews');
    fs.mkdirSync(outDir, { recursive: true });
    for (const [t, name] of [
      [16.8, 'ep03_1_camera_5x.png'],
      [30.5, 'ep03_2_ai_car.png'],
      [38.5, 'ep03_3_pinyin.png'],
      [56.6, 'ep03_4_door_unlocked.png']
    ]) {
      await page.evaluate((s) => window.renderAt(s), t);
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(outDir, name), Buffer.from(data, 'base64'));
      console.log('Saved preview:', name);
    }
    await browser.close();
    return;
  }

  const fps = 30, duration = 62.0, totalFrames = Math.round(duration * fps);
  const outVideo = path.join(EP_DIR, '23点准时晚安_第3集_白色网约车_母版高清.mp4');
  const audioPath = path.join(EP_DIR, 'ep03_soundtrack.wav');

  // MASTER-GRADE LOSSLESS PNG PIPE + H.264 High Profile CRF 15!
  console.log(`Master-Grade Rendering ${totalFrames} PNG frames (1080x1920 @ ${fps}fps, CRF 15) to ${outVideo}...`);
  const ff = spawn(findFfmpeg(), [
    '-y',
    '-f', 'image2pipe', '-vcodec', 'png', '-r', String(fps), '-i', '-',
    '-i', audioPath,
    '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.2',
    '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart',
    outVideo
  ], { stdio: ['pipe', 'inherit', 'pipe'] });

  let ffErr = '';
  ff.stderr.on('data', (d) => { ffErr += d.toString(); });
  const t0 = Date.now();
  for (let i = 0; i < totalFrames; i++) {
    await page.evaluate((s) => window.renderAt(s), i / fps);
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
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
