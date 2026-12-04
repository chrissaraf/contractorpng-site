#!/usr/bin/env node
// Έλεγχος σε πολλούς browsers (Chromium, Firefox, WebKit) και σε κινητό/υπολογιστή.
// Χρήση: node check.js --base http://127.0.0.1:8090 --paths "/demo/owner,/demo/worker#prog" [--browsers chromium,firefox,webkit] [--out /tmp/cb] [--shots]
// Μόνο ανάγνωση: ανοίγει σελίδες, δεν πατά κουμπιά αποθήκευσης. Βγάζει report.json και report.md. Έξοδος 1 αν υπάρχει ΥΨΗΛΟ.
const fs = require('fs'), path = require('path');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : (process.argv[i + 1] && !process.argv[i + 1].startsWith('--') ? process.argv[i + 1] : true); };
const BASE = String(arg('base', 'http://127.0.0.1:8090')).replace(/\/$/, '');
const PATHS = String(arg('paths', '/')).split(',').map(s => s.trim()).filter(Boolean);
const BROWSERS = String(arg('browsers', 'chromium,firefox,webkit')).split(',');
const OUT = String(arg('out', '/tmp/cross-browser'));
const SHOTS = !!arg('shots', false);
let pw; try { pw = require('playwright'); } catch (e) { console.error('Λείπει το playwright (npm i --no-save playwright)'); process.exit(2); }
// Προφίλ: 2 μεγέθη του κιτ + δύο συσκευές που ξεχωρίζουν (Android Chrome, iPhone Safari)
const PROFILES = [
  { name: 'kinito-390', viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, mobile: true },
  { name: 'ypologistis-1440', viewport: { width: 1440, height: 900 }, mobile: false },
  { name: 'android-pixel7', device: 'Pixel 7', only: ['chromium'], mobile: true },
  { name: 'iphone-14', device: 'iPhone 14', only: ['webkit'], mobile: true },
];
// Μετρήσεις μέσα στη σελίδα. Δεν αλλάζουν τίποτα.
const MEASURE = () => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !e.closest('[inert],[hidden],[aria-hidden="true"]'); };
  const de = document.documentElement;
  const out = { hscroll: de.scrollWidth - de.clientWidth, smallInputs: [], smallTargets: 0, clippedTime: [], clippedText: [], noLabel: 0 };
  document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]),select,textarea').forEach(e => {
    if (!vis(e)) return;
    const fs = parseFloat(getComputedStyle(e).fontSize);
    if (fs < 16) out.smallInputs.push((e.id || e.name || e.tagName) + ':' + fs);
    if (/^(time|date|datetime-local|month)$/.test(e.type)) {
      // πεδίο ώρας/ημερομηνίας: το περιεχόμενο δεν πρέπει να ξεχειλίζει (π.χ. «08:00 AM» πάνω στο «08:00» στο Safari)
      if (e.scrollWidth > e.clientWidth + 1) out.clippedTime.push((e.id || e.name || e.type) + ' ' + e.scrollWidth + '>' + e.clientWidth);
    }
    const lab = e.getAttribute('aria-label') || (e.id && document.querySelector('label[for="' + CSS.escape(e.id) + '"]')) || e.closest('label') || e.getAttribute('title') || e.getAttribute('placeholder');
    if (!lab) out.noLabel++;
  });
  document.querySelectorAll('a[href],button,[role=button],summary').forEach(e => {
    if (!vis(e)) return; const r = e.getBoundingClientRect();
    if (r.height < 44 || r.width < 44) out.smallTargets++;
  });
  document.querySelectorAll('button,a,.btn,td,th,h1,h2,h3').forEach(e => {
    if (!vis(e) || !e.textContent.trim()) return;
    const s = getComputedStyle(e);
    if ((s.overflow === 'hidden' || s.textOverflow === 'ellipsis') && e.scrollWidth > e.clientWidth + 2 && out.clippedText.length < 8) out.clippedText.push(e.textContent.trim().slice(0, 40));
  });
  return out;
};
// Ασφάλεια από κρέμασμα: κάθε βήμα έχει όριο χρόνου και ο έλεγχος συνολικά 8 λεπτά· ό,τι δεν πρόλαβε γράφεται «δεν ελέγχθηκε».
const T = (pr, ms, what) => Promise.race([pr, new Promise((_, rej) => setTimeout(() => rej(new Error('timeout ' + what)), ms))]);
const DEADLINE = Date.now() + 8 * 60 * 1000;
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const rows = [], notChecked = [];
  for (const bn of BROWSERS) {
    if (Date.now() > DEADLINE) { notChecked.push(`${bn}: δεν ελέγχθηκε (όριο χρόνου)`); continue; }
    let browser;
    try { browser = await T(pw[bn].launch(), 60000, 'launch'); } catch (e) { notChecked.push(`${bn}: δεν ξεκίνησε (${String(e.message).split('\n')[0]})`); continue; }
    for (const p of PROFILES) {
      if (p.only && !p.only.includes(bn)) continue;
      const opts = p.device ? { ...pw.devices[p.device] } : { viewport: p.viewport, isMobile: p.isMobile && bn !== 'firefox', hasTouch: p.hasTouch && bn !== 'firefox', locale: 'en-US' };
      if (bn === 'webkit') opts.serviceWorkers = 'block'; // Playwright WebKit σε Linux κολλά με service worker (διαπιστώθηκε στο PARON 28/11): ο έλεγχος δεν καλύπτει το PWA offline
      if (p.device) opts.locale = 'en-US'; // αγγλικό locale: έτσι εμφανίζεται το AM/PM στα πεδία ώρας
      let ctx; try { ctx = await T(browser.newContext(opts), 30000, 'context'); } catch (e) { notChecked.push(`${bn}/${p.name}: ${String(e.message).split('\n')[0]}`); continue; }
      for (const pth of PATHS) {
        const page = await ctx.newPage(); const errs = [];
        page.on('pageerror', e => errs.push('pageerror: ' + String(e.message).slice(0, 120)));
        page.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text().slice(0, 120)); });
        page.on('response', r => { if (r.status() >= 400 && !/favicon/.test(r.url())) errs.push(r.status() + ' ' + r.url().replace(BASE, '').slice(0, 80)); });
        const row = { browser: bn, profile: p.name, path: pth, errs };
        try {
          await T(page.goto(BASE + pth, { waitUntil: 'load', timeout: 20000 }), 30000, 'goto');
          await page.waitForTimeout(700);
          Object.assign(row, await T(page.evaluate(MEASURE), 20000, 'measure'));
          if (SHOTS) await T(page.screenshot({ path: path.join(OUT, `${bn}-${p.name}-${pth.replace(/[^a-z0-9]+/gi, '_')}.png`) }), 20000, 'screenshot');
        } catch (e) {
          row.fail = String(e.message).split('\n')[0];
          // Διάγνωση: τι κατάσταση έχει η σελίδα όταν κρεμάει η μέτρηση
          try { row.diag = await T(page.evaluate(() => document.readyState + ' · στοιχεία ' + document.querySelectorAll('*').length), 5000, 'diag'); } catch (e2) { row.diag = 'η σελίδα δεν απαντά (' + String(e2.message).slice(0, 40) + ')'; }
          if (SHOTS) { try { await T(page.screenshot({ path: path.join(OUT, `FAIL-${bn}-${p.name}-${pth.replace(/[^a-z0-9]+/gi, '_')}.png`) }), 8000, 'screenshot'); } catch (e3) {} }
        }
        rows.push(row); await T(page.close(), 10000, 'close').catch(() => {});
      }
      await T(ctx.close(), 10000, 'ctx.close').catch(() => {});
    }
    await T(browser.close(), 15000, 'browser.close').catch(() => {});
  }
  // Σοβαρότητες: ΥΨΗΛΟ = σφάλμα σελίδας/δικτύου, οριζόντια κύλιση, ξεχειλισμένο πεδίο ώρας, αποτυχία φόρτωσης. ΜΕΣΑΙΟ = πεδίο <16px στο κινητό, κομμένο κείμενο. ΧΑΜΗΛΟ = μικροί στόχοι αφής.
  const f = [];
  for (const r of rows) {
    const w = `${r.browser} · ${r.profile} · ${r.path}`, mob = /kinito|android|iphone/.test(r.profile);
    if (r.fail) { f.push(['ΥΨΗΛΟ', w, 'δεν φόρτωσε: ' + r.fail + (r.diag ? ' [' + r.diag + ']' : '')]); continue; }
    r.errs.forEach(e => f.push(['ΥΨΗΛΟ', w, e]));
    if (r.hscroll > 1) f.push(['ΥΨΗΛΟ', w, `οριζόντια κύλιση ${r.hscroll}px`]);
    r.clippedTime.forEach(c => f.push(['ΥΨΗΛΟ', w, 'πεδίο ώρας/ημερομηνίας ξεχειλίζει: ' + c]));
    if (mob && r.smallInputs.length) f.push(['ΜΕΣΑΙΟ', w, 'πεδία <16px (ζουμ iOS): ' + [...new Set(r.smallInputs)].slice(0, 6).join(', ')]);
    if (r.clippedText.length) f.push(['ΜΕΣΑΙΟ', w, 'κομμένο κείμενο: ' + r.clippedText.join(' | ')]);
    if (mob && r.smallTargets) f.push(['ΧΑΜΗΛΟ', w, `${r.smallTargets} στόχοι αφής <44px`]);
    if (r.noLabel) f.push(['ΧΑΜΗΛΟ', w, `${r.noLabel} πεδία χωρίς ετικέτα`]);
  }
  const rank = { 'ΥΨΗΛΟ': 0, 'ΜΕΣΑΙΟ': 1, 'ΧΑΜΗΛΟ': 2 }; f.sort((a, b) => rank[a[0]] - rank[b[0]]);
  const checked = [...new Set(rows.map(r => r.browser))];
  let md = `# Έλεγχος σε πολλούς browsers\n\nΕλέγχθηκαν: ${checked.join(', ') || 'κανένας'} · σελίδες: ${PATHS.join(', ')}\n`;
  const nc = BROWSERS.filter(b => !checked.includes(b)).map(b => `${b}: δεν ελέγχθηκε` + (notChecked.find(n => n.startsWith(b + ':')) ? ' (' + notChecked.find(n => n.startsWith(b + ':')).replace(/^[^:]+: /, '') + ')' : '')).concat(notChecked.filter(n => !BROWSERS.some(b => !checked.includes(b) && n.startsWith(b + ':'))));
  md += nc.length ? `\n**Δεν ελέγχθηκαν:** ${nc.join(' · ')}\n` : '';
  md += `\n| Σοβ. | Πού | Τι |\n|---|---|---|\n` + (f.length ? f.map(x => `| ${x[0]} | ${x[1]} | ${x[2]} |`).join('\n') : '| — | — | Κανένα εύρημα |') + '\n';
  fs.writeFileSync(path.join(OUT, 'report.json'), JSON.stringify({ rows, findings: f, notChecked: nc }, null, 1));
  fs.writeFileSync(path.join(OUT, 'report.md'), md);
  console.log(md);
  if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, md);
  process.exit(f.some(x => x[0] === 'ΥΨΗΛΟ') ? 1 : 0);
})();
