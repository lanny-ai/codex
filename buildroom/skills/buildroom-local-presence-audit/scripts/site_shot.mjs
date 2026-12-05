#!/usr/bin/env node
/*
 * Local Presence Audit: a picture of the business's home page as a phone shows it, for the dossier.
 *
 *   node site_shot.mjs https://example.com Audits/SLUG/site.png
 *
 * It opens the one address it is given at a phone's width and saves what a visitor sees first. It clicks nothing,
 * fills in nothing and signs in to nothing. Then set business.screenshot to "site.png" in the audit.
 * Needs Playwright (npm i playwright, then npx playwright install chromium), or CHROME_PATH pointing at an
 * installed Chrome, Edge or Chromium. Without it, skip the picture: the page is complete without one.
 */
import { createRequire } from 'node:module';
import path from 'node:path';

const [url, out] = process.argv.slice(2);
if (!url || !out || !/^https?:\/\//.test(url)) { console.error('Usage: node site_shot.mjs https://address OUT.png'); process.exit(2); }

function loadPlaywright() {
  const req = createRequire(path.join(process.cwd(), 'x.js'));
  for (const name of ['playwright', 'playwright-core']) {
    try { return req(name); } catch { /* next */ }
    try { return createRequire(import.meta.url)(name); } catch { /* next */ }
  }
  console.error('Playwright is not installed, so no picture was taken. The page works without one.');
  process.exit(2);
}

const { chromium } = loadPlaywright();
let browser;
try {
  browser = await chromium.launch(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {});
} catch (e) {
  console.error('Could not start a browser, so no picture was taken. ' + (e?.message || '').split('\n')[0]);
  process.exit(2);
}
try {
  const page = await browser.newPage({ viewport: { width: 390, height: 780 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' });
  await page.goto(url, { waitUntil: 'load', timeout: 30000 });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: out, type: 'png' });
  console.log(JSON.stringify({ saved: out, of: page.url(), note: 'The first screen of the home page at a phone width. Set business.screenshot to this file name in the audit.' }));
} catch (e) {
  console.error('The page could not be pictured: ' + (e?.message || '').split('\n')[0]);
  process.exitCode = 1;
} finally {
  await browser.close();
}
