import fs from 'fs';
import path from 'path';
import { spawn, execSync } from 'child_process';
import puppeteer from 'puppeteer-core';

const S3_DIR = process.cwd();

const EPISODES = [
  { id: 'ep02', html: 'ep02/scene_s3_ep02.html', audio: 'ep02/s3_ep02_soundtrack.wav', out: 'ep02/共享账号_02_消失的七天_母版高清.mp4', dur: 62.0, sampleT: 42.5 },
  { id: 'ep03', html: 'ep03/scene_s3_ep03.html', audio: 'ep03/s3_ep03_soundtrack.wav', out: 'ep03/共享账号_03_法人代表_母版高清.mp4', dur: 62.0, sampleT: 14.0 },
  { id: 'ep04', html: 'ep04/scene_s3_ep04.html', audio: 'ep04/s3_ep04_soundtrack.wav', out: 'ep04/共享账号_04_第四条提问_母版高清.mp4', dur: 63.0, sampleT: 51.0 },
  { id: 'ep05', html: 'ep05/scene_s3_ep05.html', audio: 'ep05/s3_ep05_soundtrack.wav', out: 'ep05/共享账号_05_这次是真的晚安_母版高清.mp4', dur: 65.0, sampleT: 55.2 }
];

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

async function renderEpisode(browser, ffmpegPath, ep) {
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
  const url = 'file:///' + path.join(S3_DIR, ep.html).replace(/\\/g, '/');
  await page.goto(url, { waitUntil: 'networkidle0' });
  const cdp = await page.target().createCDPSession();

  const fps = 30, totalFrames = Math.round(ep.dur * fps);
  const outPath = path.join(S3_DIR, ep.out);
  const audioPath = path.join(S3_DIR, ep.audio);

  console.log(`\n=== [${ep.id}] Rendering ${totalFrames} PNG frames -> ${ep.out} ===`);
  const ff = spawn(ffmpegPath, [
    '-y',
    '-f', 'image2pipe', '-vcodec', 'png', '-r', String(fps), '-i', '-',
    '-i', audioPath,
    '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.2',
    '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart',
    outPath
  ], { stdio: ['pipe', 'inherit', 'pipe'] });

  let ffErr = '';
  ff.stderr.on('data', (d) => { ffErr += d.toString(); });
  const t0 = Date.now();
  for (let i = 0; i < totalFrames; i++) {
    await page.evaluate((s) => window.renderAt(s), i / fps);
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
    const buf = Buffer.from(data, 'base64');
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if ((i + 1) % 600 === 0 || i === totalFrames - 1) {
      console.log(`[${ep.id}] ${i + 1}/${totalFrames} (${(((i+1)/totalFrames)*100).toFixed(1)}%) - ${((Date.now()-t0)/1000).toFixed(1)}s`);
    }
  }
  ff.stdin.end();
  await new Promise((resolve, reject) => {
    ff.on('close', (code) => code === 0 ? resolve() : reject(new Error(ffErr.slice(-800))));
  });
  await page.close();
  console.log(`[${ep.id}] DONE -> ${outPath}`);
}

async function main() {
  const isPreview = process.argv.includes('--preview');
  const browser = await puppeteer.launch({
    executablePath: findChrome(),
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--window-size=1080,1920', '--force-device-scale-factor=1']
  });

  if (isPreview) {
    const outDir = path.join(S3_DIR, 'previews');
    fs.mkdirSync(outDir, { recursive: true });
    for (const ep of EPISODES) {
      const page = await browser.newPage();
      await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
      await page.goto('file:///' + path.join(S3_DIR, ep.html).replace(/\\/g, '/'), { waitUntil: 'networkidle0' });
      const cdp = await page.target().createCDPSession();
      await page.evaluate((s) => window.renderAt(s), ep.sampleT);
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
      const p = path.join(outDir, `qa_${ep.id}.png`);
      fs.writeFileSync(p, Buffer.from(data, 'base64'));
      console.log('Saved QA preview:', p);
      await page.close();
    }
    await browser.close();
    return;
  }

  const ffmpegPath = findFfmpeg();
  const onlyArg = process.argv.find((a) => a.startsWith('--only='));
  const targetEps = onlyArg
    ? EPISODES.filter((e) => onlyArg.slice(7).split(',').includes(e.id))
    : EPISODES;
  for (const ep of targetEps) {
    await renderEpisode(browser, ffmpegPath, ep);
  }
  await browser.close();
  console.log('\nALL EP02-EP05 MASTER RENDERS COMPLETE!');
}

main().catch((e) => { console.error(e); process.exit(1); });
