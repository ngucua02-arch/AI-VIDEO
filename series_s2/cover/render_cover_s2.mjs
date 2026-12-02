import fs from 'fs';
import path from 'path';
import puppeteer from 'puppeteer-core';

const DIR = process.cwd();
const URL = 'file:///' + path.join(DIR, 'cover_s2.html').replace(/\\/g, '/');

function findChrome() {
  for (const p of [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe'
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

  for (const [h, padY, padB, outName] of [
    [1440, '72px', '68px', '未知设备_封面_3比4.png'],
    [1920, '140px', '130px', '未知设备_封面_9比16.png']
  ]) {
    await page.setViewport({ width: 1080, height: h, deviceScaleFactor: 1 });
    await page.goto(URL, { waitUntil: 'networkidle0' });
    await page.evaluate((hh, py, pb) => {
      document.documentElement.style.setProperty('--h', hh + 'px');
      document.documentElement.style.setProperty('--pad-y', py);
      document.documentElement.style.setProperty('--pad-b', pb);
    }, h, padY, padB);
    await page.screenshot({ path: path.join(DIR, outName), type: 'png' });
    console.log('Saved cover:', outName);
  }
  await browser.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
