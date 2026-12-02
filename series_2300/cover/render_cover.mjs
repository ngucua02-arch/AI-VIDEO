import fs from 'fs';
import path from 'path';
import puppeteer from 'puppeteer-core';

const DIR = process.cwd();
const URL = 'file:///' + path.join(DIR, 'cover.html').replace(/\\/g, '/');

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

  // 1. 3:4 Cover (1080x1440 — Douyin / Shipinhao / Xiaohongshu Grid Gold Standard!)
  await page.setViewport({ width: 1080, height: 1440, deviceScaleFactor: 1 });
  await page.goto(URL, { waitUntil: 'networkidle0' });
  await page.evaluate(() => {
    document.documentElement.style.setProperty('--h', '1440px');
    document.documentElement.style.setProperty('--pad-y', '64px');
    document.documentElement.style.setProperty('--pad-b', '62px');
  });
  await page.screenshot({ path: path.join(DIR, '23点准时晚安_封面_3比4.png'), type: 'png' });
  console.log('Saved 3:4 cover');

  // 2. 9:16 Cover (1080x1920 — Full-screen Vertical Feed Cover!)
  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
  await page.evaluate(() => {
    document.documentElement.style.setProperty('--h', '1920px');
    document.documentElement.style.setProperty('--pad-y', '165px');
    document.documentElement.style.setProperty('--pad-b', '185px');
  });
  await page.screenshot({ path: path.join(DIR, '23点准时晚安_封面_9比16.png'), type: 'png' });
  console.log('Saved 9:16 cover');

  await browser.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
