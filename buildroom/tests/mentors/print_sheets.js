// How many sheets a page prints on, at Letter and at A4, with the browser's own default print margins left to the page's CSS.
// node print_sheets.js page.html [more.html ...]   prints one JSON line: {"page.html": {"letter": 2, "a4": 2}, ...}
// Uses the Playwright that is already on the machine; installs nothing.
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const file of process.argv.slice(2)) {
    const page = await browser.newPage();
    await page.goto('file://' + path.resolve(file));
    const row = {};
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
