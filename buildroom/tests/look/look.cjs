// The pages in a real browser. node look.cjs JOB.json: prints one JSON object. Job: {pages: [file], widths: [n], contrast: [file], controls: {name: file}}
const {chromium} = require('playwright'), fs = require('fs');
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), url = f => 'file://' + f;
(async () => {
  const b = await chromium.launch(), out = {wide: [], pages: {}, errors: [], asked: [], paper: [], contrast: [], c: {}};
  const open = async (f, o = {}) => { const c = await b.newContext({viewport: {width: 1200, height: 900}, ...o}), p = await c.newPage(); p.on('pageerror', e => out.errors.push(f + ': ' + e.message));
    p.on('request', r => /^(file|data|blob):/.test(r.url()) || out.asked.push(r.url())); await p.goto(url(f)); return p; };
  for (const f of job.pages) {
    const p = await open(f);
    for (const w of job.widths) { await p.setViewportSize({width: w, height: 900}); const s = await p.evaluate(() => document.documentElement.scrollWidth); if (s > w) out.wide.push([f, w, s]); }
    await p.setViewportSize({width: 1200, height: 900});
    const pdf = await p.pdf({preferCSSPageSize: true, printBackground: true});
    out.pages[f] = (pdf.toString('latin1').match(/\/Type\s*\/Page\b(?!s)/g) || []).length;
    await p.emulateMedia({media: 'print'});
    const bg = await p.evaluate(() => [getComputedStyle(document.documentElement).backgroundColor, getComputedStyle(document.body).backgroundColor, [...document.querySelectorAll('.btn,.lab')].filter(e => e.getClientRects().length).length]);
    if (bg[0] !== 'rgb(255, 255, 255)' || bg[1] !== 'rgb(255, 255, 255)' || bg[2]) out.paper.push([f, ...bg]);
    await p.context().close();
  }
  // Contrast: each line of text against the pixels that are really behind it, with the text hidden.
  const lab = await b.newPage();
  for (const f of job.contrast) for (const w of [1200, 390]) {
    const p = await open(f, {viewport: {width: w, height: 900}, reducedMotion: 'reduce'}); await p.waitForTimeout(120);
    const T = await p.evaluate(() => { const o = [], W = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      while (W.nextNode()) { const n = W.currentNode, e = n.parentElement; if (!n.data.trim() || e.closest('.vh,script,style,option,[hidden]') || !e.checkVisibility({opacityProperty: true, visibilityProperty: true})) continue;
        const s = getComputedStyle(e), svg = e instanceof SVGElement; if (s.webkitTextFillColor === 'rgba(0, 0, 0, 0)' || (!svg && s.color === 'rgba(0, 0, 0, 0)')) continue;
        let op = 1; for (let q = e; q; q = q.parentElement) op *= +getComputedStyle(q).opacity;
        const r = document.createRange(); r.selectNodeContents(n);
        for (const q of r.getClientRects()) if (q.width > 4 && q.height > 4 && q.left >= 0 && q.right <= innerWidth) o.push({t: n.data.trim().slice(0, 40), c: svg ? s.fill : s.color, op, x: q.left + scrollX, y: q.top + scrollY, w: q.width, h: q.height}); }
      return o; });
    await p.addStyleTag({content: '*,*:before,*:after{-webkit-text-fill-color:transparent!important;text-shadow:none!important;text-decoration-color:transparent!important}svg text{fill:transparent!important}'});
    const shot = (await p.screenshot({fullPage: true})).toString('base64');
    out.contrast.push([f, w, T.length, await lab.evaluate(async ([s, T]) => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode();
      const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d', {willReadFrequently: true}); g.drawImage(i, 0, 0);
      const d = document.createElement('canvas').getContext('2d', {willReadFrequently: true}), rgba = v => { d.clearRect(0, 0, 1, 1); d.fillStyle = v; d.fillRect(0, 0, 1, 1); return [...d.getImageData(0, 0, 1, 1).data]; };
      const L = a => { const v = a.map(x => { x /= 255; return x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
      return T.map(t => { const f = rgba(t.c), a = f[3] / 255 * t.op, q = [];
        for (let x = .5; x < 8; x++) for (let y = .5; y < 4; y++) { const b = [...g.getImageData(Math.min(i.width - 1, t.x + t.w * x / 8), Math.min(i.height - 1, t.y + t.h * y / 4), 1, 1).data].slice(0, 3), l = L(b.map((v, k) => f[k] * a + v * (1 - a))), n = L(b); q.push((Math.max(l, n) + .05) / (Math.min(l, n) + .05)); }
        q.sort((a, b) => a - b); return [+q[Math.floor(q.length * .15)].toFixed(2), t.t]; }).filter(x => x[0] < 4.5).slice(0, 5); }, [shot, T])]);
    await p.context().close();
  }
  const k = job.controls;
  if (k) {
    let p = await open(k.funnel);
    out.c.funnel = await p.evaluate(() => { const q = x => document.querySelector(x), s = q('#rp0'); const at = () => [q('#ep0').textContent, q('#dp0').textContent]; const a = at(); q('#sp0').value = 1; q('#sp0').onchange(); s.value = 50; s.oninput(); return [a, at(), q('#lp0').hidden]; });
    p = await open(k.spread);
    out.c.spread = await p.evaluate(() => { const q = x => document.querySelector(x), r = () => [...document.querySelectorAll('#ip0 li')].map(e => [e.querySelector('.nm b').textContent, e.querySelector('.to').textContent.replace(/\s+/g, ' ')]); const a = r(); q('#sp0').value = 3; q('#sp0').onchange(); return [a, r(), q('#ap0').textContent]; });
    p = await open(k.voices);
    const vis = () => p.evaluate(() => [...document.querySelectorAll('.vo figure')].filter(f => f.checkVisibility()).length);
    out.c.voices = [await vis()]; await p.click('.pick button:nth-of-type(2)'); out.c.voices.push(await vis(), await p.evaluate(() => document.querySelectorAll('.pick [aria-pressed=true]').length));
    // copy: the clipboard, then a browser that refuses it, then one that refuses everything
    p = await open(k.copy, {permissions: ['clipboard-read', 'clipboard-write']});
    await p.click('[data-copy=s10]'); await p.waitForTimeout(60); out.c.copy = [await p.evaluate(() => navigator.clipboard.readText()), await p.textContent('[data-copy=s10]')];
    await p.evaluate(() => { Object.defineProperty(navigator, 'clipboard', {value: undefined}); const x = document.execCommand.bind(document); document.execCommand = c => (window.asked = document.activeElement.value, x(c)); });
    await p.click('[data-copy=s10s]'); await p.waitForTimeout(60); out.c.old = [await p.evaluate(() => window.asked), await p.textContent('[data-copy=s10s]')];
    await p.evaluate(() => { document.execCommand = () => false; }); await p.click('[data-copy=s11]'); await p.waitForTimeout(60);
    out.c.refused = await p.evaluate(() => [String(getSelection()), document.querySelector('[data-copy=s11]').closest('.pc').querySelector('.said').textContent]);
    // On a busy machine Chrome can open a page from disk before that page's saved values are ready (about 1 time in 100; the values are safe
    // and are there on the next load; never from a server). So a reload that finds the store empty is done again.
    const again = async p => { for (let i = 0; i < 6; i++) { await p.reload(); if (await p.evaluate(() => localStorage.length)) return; await p.waitForTimeout(200); } };
    // ticks stay
    p = await open(k.ticks); const n = p.locator('.ck input'); await n.nth(1).check(); const said = await p.textContent('.ckn'); await again(p); out.c.ticks = [said, await n.nth(1).isChecked(), await n.nth(0).isChecked(), await p.textContent('.ckn')];
    // answers: closed on screen, open for paper, back again
    p = await open(k.answers); const o = () => p.evaluate(() => [...document.querySelectorAll('.qa')].map(d => d.open)); const a = await o(); await p.evaluate(() => dispatchEvent(new Event('beforeprint'))); const c1 = await o(); await p.evaluate(() => dispatchEvent(new Event('afterprint'))); out.c.answers = [a, c1, await o()];
    await p.keyboard.press('Tab'); await p.focus('.qa summary'); await p.keyboard.press('Enter'); out.c.key = [(await o())[0], await p.evaluate(() => getComputedStyle(document.activeElement).outlineStyle + ' ' + getComputedStyle(document.activeElement).outlineWidth)];
    // film mode: one line fills the screen
    p = await open(k.film, {viewport: {width: 390, height: 844}}); const seen = () => p.evaluate(() => [...document.querySelectorAll('.fi li')].filter(e => e.checkVisibility()).length);
    await p.click('.open1'); out.c.film = [await seen(), await p.textContent('.at1')]; await p.click('.go1'); out.c.film.push(await p.textContent('.at1')); const lab1 = p.locator('.fi li.cur label').first(); out.c.film.push((await lab1.textContent()).trim()); await lab1.click(); out.c.film.push(await p.locator('.fi li.cur input').first().isChecked());
    await p.keyboard.press('Escape'); await p.waitForFunction(() => document.querySelector('.fi > ol'), null, {timeout: 5000}).catch(() => {}); out.c.film.push(await seen()); await again(p); out.c.film.push(await p.evaluate(() => document.querySelectorAll('.fi input:checked').length));
    // a procedure: ticks, then a new run
    p = await open(k.steps); await p.locator('.do2 input').nth(0).check(); await p.locator('.do2 input').nth(1).check(); out.c.steps = [await p.textContent('.run1 b')]; await again(p); out.c.steps.push(await p.textContent('.run1 b')); await p.click('.run1 button'); out.c.steps.push(await p.textContent('.run1 b'), await p.evaluate(() => document.querySelectorAll('.do2 input:checked').length));
    // the run sheet, by a clock in another time zone than the room's
    { const c = await b.newContext({timezoneId: 'Asia/Tokyo'}); p = await c.newPage(); p.on('pageerror', e => out.errors.push(e.message)); await p.clock.install({time: new Date('2027-02-17T15:00:00Z')}); await p.goto(url(k.clock)); const T = s => p.textContent(s); out.c.clock = [await p.evaluate(() => document.querySelector('.nw1').hidden)];
      await p.clock.setFixedTime(new Date('2027-02-18T15:42:20Z')); await p.reload(); out.c.clock.push(await T('.big1'), await T('.cnt'), await T('.nx1'));
      await p.clock.setFixedTime(new Date('2027-02-18T16:07:20Z')); await p.click('.cq li:nth-child(5) button'); out.c.clock.push(await T('.big1'), await T('.cq li:nth-child(5) .tm'), await T('.st2')); await p.click('.nw1 .btn'); out.c.clock.push(await T('.cq li:nth-child(5) .tm')); await c.close(); }
    // no scripts: everything but the controls reads
    p = await open(k.funnel, {javaScriptEnabled: false}); out.c.off = [await p.locator('.lab').isVisible(), await p.locator('.fn .ct').first().isVisible()];
    p = await open(k.answers, {javaScriptEnabled: false}); out.c.off.push(await p.locator('.qa div').first().isVisible(), await p.locator('.btn').count() ? await p.locator('.btn').first().isVisible() : false);
    p = await open(k.scores, {reducedMotion: 'reduce'}); out.c.still = await p.evaluate(() => document.getAnimations().length);
  }
  console.log(JSON.stringify(out)); await b.close();
})();
