#!/usr/bin/env node
/*
 * Local Presence Audit: the one-page sheet as a PDF, for printing or attaching to an email.
 *
 *   node leave_pdf.mjs Audits/SLUG/leave-behind.html [Audits/SLUG/leave-behind.pdf]
 *
 * It opens the sheet that `audit.py leave` made, checks that it fits one Letter page, and saves a PDF beside it.
 * Nothing goes online. Needs Playwright (npm i playwright, then npx playwright install chromium), or CHROME_PATH
 * pointing at an installed Chrome, Edge or Chromium. Without it, open the sheet in a browser and print it.
 */
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import fs from 'node:fs';
import path from 'node:path';

const [src, dest] = process.argv.slice(2);
if (!src || !fs.existsSync(src)) { console.error('Usage: node leave_pdf.mjs Audits/SLUG/leave-behind.html [OUT.pdf]'); process.exit(2); }
const out = dest || src.replace(/\.html?$/i, '') + '.pdf';

function loadPlaywright() {
  const req = createRequire(path.join(process.cwd(), 'x.js'));
  for (const name of ['playwright', 'playwright-core']) {
    try { return req(name); } catch { /* next */ }
    try { return createRequire(import.meta.url)(name); } catch { /* next */ }
  }
  console.error('Playwright is not installed, so no PDF was made. Open the sheet in a browser and print it.');
  process.exit(2);
}

const { chromium } = loadPlaywright();
let browser;
try {
  browser = await chromium.launch(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {});
} catch (e) {
  console.error('Could not start a browser, so no PDF was made. ' + (e?.message || '').split('\n')[0]);
  process.exit(2);
}
try {
  const page = await browser.newPage({ viewport: { width: 816, height: 1056 } });
  await page.goto(pathToFileURL(path.resolve(src)).href);
  await page.emulateMedia({ media: 'print' });
  const fits = await page.evaluate(() => { const s = document.querySelector('.sheet'); return !!s && s.scrollHeight <= s.clientHeight + 1 && s.scrollWidth <= s.clientWidth + 1; });
  await page.pdf({ path: out, format: 'Letter', printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  console.log(JSON.stringify({ saved: out, fits_one_page: fits, note: fits ? 'One page.' : 'Some text ran past the page and was cut off. Shorten what was seen on the three fixes and run it again.' }));
} finally {
  await browser.close();
}
