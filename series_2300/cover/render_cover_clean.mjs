import fs from 'fs';
import path from 'path';
import puppeteer from 'puppeteer-core';

const DIR = process.cwd();
const HTML_PATH = path.join(DIR, 'cover.html');
const CLEAN_HTML = fs.readFileSync(HTML_PATH, 'utf8')
  .replace('高能悬疑录屏剧 · 第一季全 5 集', '深夜悬疑故事 · 细思极恐完整版');
const CLEAN_PATH = path.join(DIR, 'cover_shipinhao.html');
fs.writeFileSync(CLEAN_PATH, CLEAN_HTML, 'utf8');

function findChrome() {
  for (const p of [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
  ]) if (fs.existsSync(p)) return p;
  throw new Error('No Chrome/Edge found');
}

async function main() {
  const browser = await puppeteer.launch({
    executablePath: findChrome(),
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--force-device-scale-factor=1']
  });
  const page = await browser.newPage();
  const url = 'file:///' + CLEAN_PATH.replace(/\\/g, '/');

  await page.setViewport({ width: 1080, height: 1440, deviceScaleFactor: 1 });
  await page.goto(url, { waitUntil: 'networkidle0' });
  await page.evaluate(() => {
    document.documentElement.style.setProperty('--h', '1440px');
    document.documentElement.style.setProperty('--pad-y', '64px');
    document.documentElement.style.setProperty('--pad-b', '62px');
  });
  await page.screenshot({ path: path.join(DIR, '23点准时晚安_视频号完整版封面_3比4.png'), type: 'png' });

  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
  await page.evaluate(() => {
    document.documentElement.style.setProperty('--h', '1920px');
    document.documentElement.style.setProperty('--pad-y', '165px');
    document.documentElement.style.setProperty('--pad-b', '185px');
  });
  await page.screenshot({ path: path.join(DIR, '23点准时晚安_视频号完整版封面_9比16.png'), type: 'png' });

  await browser.close();
  console.log('Saved clean Shipinhao covers!');
}

main().catch((e) => { console.error(e); process.exit(1); });
