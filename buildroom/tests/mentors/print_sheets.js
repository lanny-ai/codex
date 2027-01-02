// How many sheets a page prints on, at Letter and at A4, with the browser's own default print margins left to the page's CSS.
// node print_sheets.js [--type] page.html [more.html ...]   prints one JSON line: {"page.html": {"letter": 2, "a4": 2}, ...}; --type adds "min_pt"
// Uses the Playwright that is already on the machine; installs nothing.
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  const out = {};
  const type = process.argv[2] === '--type';  // also give the smallest type on the printed page, in points
  for (const file of process.argv.slice(type ? 3 : 2)) {
    const page = await browser.newPage();
    await page.goto('file://' + path.resolve(file));
    const row = {};
    if (type) {
      await page.emulateMedia({ media: 'print' });
      row.min_pt = await page.evaluate(() => {
        let min = 999;
        const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        for (let n = walk.nextNode(); n; n = walk.nextNode()) {
          const el = n.parentElement, cs = el && getComputedStyle(el);
          if (!n.nodeValue.trim() || !cs || cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
          min = Math.min(min, parseFloat(cs.fontSize));
        }
        return Math.round(min * 0.75 * 100) / 100;
      });
    }
    for (const format of ['Letter', 'A4']) {
      const pdf = await page.pdf({ format, preferCSSPageSize: false, printBackground: false });
      row[format.toLowerCase()] = (pdf.toString('latin1').match(/\/Type\s*\/Page[^s]/g) || []).length;
    }
    out[path.basename(file)] = row;
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(String(e)); process.exit(1); });
