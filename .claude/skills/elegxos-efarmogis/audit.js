// Γενικός αυτόματος έλεγχος εμφάνισης: node audit.js <config.json>
// config: { base, out, login:{url,fields:{sel:value},submit}, seeds:[paths], skip:[regex], max, viewports }
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const VPS = cfg.viewports || [{ n: '360', w: 360, h: 740, m: true }, { n: '390', w: 390, h: 844, m: true }, { n: '1440', w: 1440, h: 900, m: false }];
const SKIP = (cfg.skip || ['logout', 'signout', 'delete', 'remove', 'sesion', 'export', 'download', '\\.pdf', '\\.zip', '\\.xlsx', '\\.csv', 'stripe']).map(s => new RegExp(s, 'i'));
fs.mkdirSync(cfg.out, { recursive: true });

const MEASURE = (isMobile) => {
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const desc = e => (e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '') + ' "' + (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 30) + '"');
  const out = {};
  out.url = location.pathname + location.search + location.hash;
  out.title = document.title;
  out.hscroll = document.documentElement.scrollWidth - innerWidth;
  const wide = [...document.querySelectorAll('body *')].filter(e => vis(e) && e.getBoundingClientRect().right > innerWidth + 1 && !e.closest('[style*="overflow"],table,pre')).slice(0, 5).map(desc);
  out.overflowEls = wide;
  // στόχοι αφής
  const tt = [...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[role=button],[role=tab],summary,label[for]')].filter(vis).filter(e => !(e.tagName === 'INPUT' && ['checkbox', 'radio'].includes(e.type) && e.closest('label')));
  out.smallTargets = tt.filter(e => { const r = e.getBoundingClientRect(); return r.height < 44 || r.width < 44; }).map(desc);
  out.fieldSmallFont = [...document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]),select,textarea')].filter(vis).filter(e => parseFloat(getComputedStyle(e).fontSize) < 16).map(desc);
  // κομμένο κείμενο
  out.clipped = [...document.querySelectorAll('body *')].filter(e => vis(e) && e.children.length === 0 && (e.innerText || '').trim()).filter(e => { const s = getComputedStyle(e); return (s.overflow !== 'visible' || s.textOverflow === 'ellipsis') && (e.scrollWidth > e.clientWidth + 1) && !e.closest('table'); }).slice(0, 8).map(desc);
  // ποσά που σπάνε
  out.brokenAmounts = [...document.querySelectorAll('body *')].filter(e => vis(e) && e.children.length === 0 && /^\s*-?\d[\d.]*,\d{2}\s?€\s*$/.test(e.innerText || '')).filter(e => e.getClientRects().length > 1 || e.getBoundingClientRect().height > parseFloat(getComputedStyle(e).lineHeight || 20) * 1.6).slice(0, 5).map(desc);
  // φόντο / iPhone
  const root = getComputedStyle(document.documentElement).backgroundColor, bd = getComputedStyle(document.body).backgroundColor;
  out.bg = { html: root, body: bd, bodyH: Math.round(document.body.getBoundingClientRect().height), innerH: innerHeight, docH: document.documentElement.scrollHeight };
  out.themeColor = (document.querySelector('meta[name=theme-color]') || {}).content || null;
  out.viewportMeta = (document.querySelector('meta[name=viewport]') || {}).content || null;
  out.usesVh = [...document.styleSheets].some(ss => { try { return [...ss.cssRules].some(r => /100vh/.test(r.cssText) && !/100dvh|-webkit-fill-available/.test(r.cssText)); } catch { return false; } });
  out.safeArea = [...document.styleSheets].some(ss => { try { return [...ss.cssRules].some(r => /safe-area-inset/.test(r.cssText)); } catch { return false; } });
  // logo
  out.logos = [...document.querySelectorAll('img,svg')].filter(e => /logo|brand/i.test((e.getAttribute('src') || '') + (e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className) + (e.getAttribute('alt') || ''))).map(e => (e.getAttribute('src') || 'svg') + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height));
  // επαναλαμβανόμενοι τίτλοι
  const hs = [...document.querySelectorAll('h1,h2,h3')].filter(vis).map(h => h.innerText.trim().toLowerCase());
  out.dupHeadings = hs.filter((h, i) => h && hs.indexOf(h) !== i);
  // «φωνάζουν»: μεγάλα συμπαγή έντονα μπλοκ
  const loud = [...document.querySelectorAll('body *')].filter(vis).filter(e => { const r = e.getBoundingClientRect(); if (r.width * r.height < 20000 || r.width < 200) return false; const c = getComputedStyle(e).backgroundColor.match(/\d+/g); if (!c) return false; const [R, G, B, A] = c.map(Number); if (A === 0) return false; const mx = Math.max(R, G, B), mn = Math.min(R, G, B); return (mx - mn) > 90 && mx > 40; });
  out.loudBlocks = loud.slice(0, 5).map(e => desc(e) + ' ' + getComputedStyle(e).backgroundColor);
  // πολλά segmented tabs
  out.tabGroups = document.querySelectorAll('[role=tablist],.tabs,.seg,.segmented,.tab-bar,nav.tabs').length;
  // κουμπιά που κολλάνε (απόσταση < 8px)
  const btns = [...document.querySelectorAll('a.btn,button,.btn,[role=button]')].filter(vis).map(e => ({ e, r: e.getBoundingClientRect() }));
  const touch = [];
  for (let i = 0; i < btns.length && touch.length < 6; i++) for (let j = i + 1; j < btns.length; j++) {
    const a = btns[i].r, b = btns[j].r; if (btns[i].e.contains(btns[j].e) || btns[j].e.contains(btns[i].e)) continue;
    const dx = Math.max(a.left - b.right, b.left - a.right), dy = Math.max(a.top - b.bottom, b.top - a.bottom);
    if ((dx < 0 && dy < 0)) continue; // επικάλυψη (συνήθως ένθετα)
    const gap = Math.max(dx, dy); if (gap >= 0 && gap < 6 && (dx < 0 || dy < 0)) { touch.push(desc(btns[i].e) + ' ↔ ' + desc(btns[j].e) + ' gap ' + Math.round(gap)); break; }
  }
  out.stuckButtons = touch;
  out.selectMisalign = (() => { const f = [...document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]),select')].filter(vis); const hs = {}; f.forEach(e => { const h = Math.round(e.getBoundingClientRect().height); hs[h] = (hs[h] || 0) + 1; }); return Object.keys(hs).length > 2 ? hs : null; })();
  return out;
};

(async () => {
  const browser = await chromium.launch();
  const results = [];
  const visited = new Set(); const queue = [...(cfg.seeds || ['/'])];
  const ctxs = {};
  for (const vp of VPS) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h }, deviceScaleFactor: 1, isMobile: vp.m, hasTouch: vp.m, userAgent: vp.m ? 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148' : undefined });
    const page = await ctx.newPage();
    page.consoleErrs = []; page.on('console', m => { if (m.type() === 'error') page.consoleErrs.push(m.text().slice(0, 160)); }); page.on('pageerror', e => page.consoleErrs.push('pageerror ' + String(e).slice(0, 160)));
    page.failed = []; page.on('response', r => { if (r.status() >= 400) page.failed.push(r.status() + ' ' + r.url().replace(cfg.base, '')); });
    if (cfg.loginFn) await require(path.resolve(cfg.loginFn))(page, cfg);
    ctxs[vp.n] = page;
  }
  // ανακάλυψη συνδέσμων στο μεγάλο viewport
  const disc = ctxs['1440'];
  const seen = new Set();
  while (queue.length && seen.size < (cfg.max || 60)) {
    const p = queue.shift(); if (seen.has(p)) continue; seen.add(p);
    try {
      const resp = await disc.goto(cfg.base + p, { waitUntil: 'networkidle', timeout: 20000 }); if (cfg.hash) { await disc.reload({ waitUntil: 'networkidle' }); await disc.waitForTimeout(500); }
      if (!cfg.hash && (!resp || resp.status() >= 400)) { results.push({ url: p, error: 'HTTP ' + (resp && resp.status()) }); continue; }
    } catch (e) { results.push({ url: p, error: String(e).slice(0, 100) }); continue; }
    const links = await disc.evaluate(() => [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')));
    for (const l of links) {
      if (!l) continue; let clean;
      if (cfg.hash) { if (!l.startsWith('#') || l.length < 2) continue; clean = l; } else { if (!l.startsWith('/') || l.startsWith('//')) continue; clean = l.split('#')[0]; if (!clean) continue; }
      if (SKIP.some(r => r.test(clean))) continue;
      const key = cfg.dedupe ? clean.replace(/\/[0-9a-f-]{6,}|\/\d+/g, '/:id') : clean;
      if (!visited.has(key)) { visited.add(key); queue.push(clean); }
    }
  }
  const pages = [...seen];
  fs.writeFileSync(path.join(cfg.out, 'pages.json'), JSON.stringify(pages, null, 1));
  for (const p of pages) {
    for (const vp of VPS) {
      const page = ctxs[vp.n]; page.consoleErrs.length = 0; page.failed.length = 0;
      try { await page.goto(cfg.base + p, { waitUntil: 'networkidle', timeout: 20000 }); if (cfg.hash) { await page.reload({ waitUntil: 'networkidle' }); await page.waitForTimeout(500); } } catch (e) { results.push({ url: p, vp: vp.n, error: String(e).slice(0, 100) }); continue; }
      await page.waitForTimeout(300);
      const m = await page.evaluate(MEASURE, vp.m);
      m.vp = vp.n; m.console = [...page.consoleErrs]; m.failed = [...page.failed];
      const name = (p.replace(/#/,'h_').replace(/[^a-z0-9]+/gi, '_').replace(/^_|_$/g, '') || 'home') + '-' + vp.n;
      m.shot = name + '.png';
      if (vp.n !== '360') { try { await page.screenshot({ path: path.join(cfg.out, m.shot), fullPage: true }); } catch {} }
      results.push(m);
    }
  }
  fs.writeFileSync(path.join(cfg.out, 'metrics.json'), JSON.stringify(results, null, 1));
  console.log('pages', pages.length, 'results', results.length);
  await browser.close();
})();
