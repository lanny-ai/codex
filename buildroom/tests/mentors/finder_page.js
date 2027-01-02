// The first tool the guide page's own search gives for each need in the finder lists, in English and in Spanish.
// node finder_page.js guide.html finder.json   prints one JSON line: {"en": {need: slug}, "es": {need: slug}, "all": {"en": {need: [slugs]}, "es": {...}}, "errors": [...]}
// Uses the Playwright that is already on the machine; installs nothing, and opens nothing but the file.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const fx = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
  const sets = [fx.dev, fx.held, fx.held2].filter(Boolean);
  const needs = [...new Set([...fx.mentor, ...fx.personas, ...(fx.mentor9 || []), ...(fx.stems || []), ...sets.flatMap(x => x.mentor)].map(x => x[1]).concat((fx.kept || []).map(x => x[0]))
    .concat(fx.other, fx.hard, fx.other9 || [], fx.hard9 || [], fx.hard_new || [], ...sets.map(x => x.other), ...sets.map(x => x.hard || []))
    .concat((fx.mentor10 || []).concat(fx.gap10 || []).map(x => x[1]), fx.hard10 || [], fx.other10 || [], (fx.held3 || {}).hard || [])
    .concat((fx.mentor11 || []).concat(fx.gap11 || [], fx.own11 || [], fx.mentor12 || [], fx.names13 || []).map(x => x[1]), fx.other11 || []))];
  // the hard sentences of the eleventh test pass are asked for every tool shown, not only the first: no mentor tool may be anywhere on the list
  const every = [...new Set([...(fx.hard11 || []), ...(fx.danger11 || []), ...((fx.held4 || {}).hard || [])])];
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const out = { en: {}, es: {}, errors: [] };
  page.on('pageerror', e => out.errors.push(String(e)));
  await page.goto('file://' + path.resolve(process.argv[2]));
  for (const lang of ['en', 'es']) {
    await page.evaluate(l => setLang(l, false), lang);
    out[lang] = await page.evaluate(ns => Object.fromEntries(ns.map(n => [n, ((find(n) || [])[0] || [0, ''])[1].replace('buildroom-', '')])), needs);
    out.all = out.all || {};
    out.all[lang] = await page.evaluate(ns => Object.fromEntries(ns.map(n => [n, (find(n) || []).map(x => x[1].replace('buildroom-', ''))])), every);
  }
  await browser.close();
  console.log(JSON.stringify(out));
})();
