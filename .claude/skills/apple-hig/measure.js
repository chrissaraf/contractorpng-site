// Μετρήσεις κανόνων Apple HIG σε σελίδα (βλ. SKILL.md). Αυτόνομη συνάρτηση: τρέχει μέσα στον browser.
// Χρήση (Playwright, σε κάθε οθόνη και viewport, ΜΟΝΟ σε staging/τοπικό με ψεύτικα δεδομένα):
//   const hig = require('./.claude/skills/apple-hig/measure.js');
//   const findings = await page.evaluate(hig.measure);        // λίστα ευρημάτων
//   console.table(findings.map(f => [f.id, f.sev, f.what, f.where]));
// Ταξινομεί: ΥΨΗΛΟ / ΜΕΣΑΙΟ / ΧΑΜΗΛΟ· «ΑΝΕΛΕΓΚΤΟ» όταν δεν μπορεί να μετρηθεί (π.χ. φόντο εικόνας).
function measure() {
  const out = [], seen = new Set();
  const vw = innerWidth, mobile = vw <= 600;
  const sel = (el) => {
    if (el === document.documentElement) return 'σελίδα';
    let s = el.tagName.toLowerCase();
    if (el.id) return s + '#' + el.id;
    const c = (el.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.');
    const t = (el.innerText || el.getAttribute('aria-label') || el.value || '').trim().slice(0, 24);
    return s + (c ? '.' + c : '') + (t ? ` «${t}»` : '');
  };
  const add = (id, sev, what, el) => {
    const rr = el.getBoundingClientRect(), key = id + '|' + what.slice(0, 20) + '|' + sel(el) + '|' + Math.round(rr.left) + ',' + Math.round(rr.top);
    if (seen.has(key)) return; seen.add(key);
    out.push({ id, sev, what, where: sel(el) });
  };
  // κρυμμένο από πρόγονο με overflow:hidden/clip (π.χ. κλειστό accordion με ύψος 0)· τα scroll containers δεν μετράνε ως κοπή
  const clipped = (el) => {
    const r = el.getBoundingClientRect();
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      const o = getComputedStyle(a);
      if (/hidden|clip/.test(o.overflowX + o.overflowY)) {
        const q = a.getBoundingClientRect();
        if (q.width < 1 || q.height < 1 || r.bottom <= q.top || r.top >= q.bottom || r.right <= q.left || r.left >= q.right) return true;
      }
    }
    return false;
  };
  const visible = (el) => {
    // Στοιχεία μέσα σε κλειστό <details> έχουν μη μηδενικό rect αλλά ΔΕΝ φαίνονται: αποκλείονται ρητά.
    const dt = el.closest('details:not([open])');
    if (dt && !el.closest('summary')) return false;
    if (el.checkVisibility && !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true, contentVisibilityAuto: true })) return false;
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    // εκτός οθόνης οριζόντια (κλειστό συρόμενο μενού, off-canvas) = δεν υπάρχει για τον χρήστη· κάθετα επιτρέπεται (κύλιση)
    return r.width > 0 && r.height > 0 && r.right > 0 && r.left < vw && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0 && !clipped(el);
  };
  // --- Στόχοι αφής (HIG: accessibility/buttons — 44×44 προεπιλογή, 28×28 απόλυτο ελάχιστο iOS) ---
  const targetSel = 'button,[role=button],[role=tab],[role=menuitem],a[href],summary,select,input:not([type=hidden]),[onclick]';
  const targets = [...document.querySelectorAll(targetSel)].filter(visible);
  for (const el of targets) {
    const r = el.getBoundingClientRect();
    const inlineText = el.tagName === 'A' && getComputedStyle(el).display === 'inline' && el.closest('p,li,td,span,label');
    const isCheck = el.matches('input[type=checkbox],input[type=radio]');
    // αόρατο input μέσα σε label που πατιέται: μετράμε το label
    const box = isCheck && el.closest('label') ? el.closest('label').getBoundingClientRect() : r;
    if (inlineText) continue;                                  // σύνδεσμος μέσα σε κείμενο: εξαίρεση WCAG 2.5.8
    if (box.width < 28 || box.height < 28) add('T1', 'ΥΨΗΛΟ', `στόχος αφής ${Math.round(box.width)}×${Math.round(box.height)} (<28)`, el);
    else if (mobile && (box.width < 44 || box.height < 44)) add('T2', 'ΥΨΗΛΟ', `στόχος αφής ${Math.round(box.width)}×${Math.round(box.height)} (<44)`, el);
  }
  // κενό ανάμεσα σε γειτονικούς στόχους. Γραμμές λίστας/μενού που είναι ήδη ≥44 δεν μετράνε: το πάτημα πέφτει στη γραμμή.
  if (mobile) for (let i = 0; i < targets.length; i++) for (let j = i + 1; j < targets.length; j++) {
    const A = targets[i], B = targets[j];
    if (A.contains(B) || B.contains(A)) continue;
    const a = A.getBoundingClientRect(), b = B.getBoundingClientRect();
    const small = (r) => r.width < 44 || r.height < 44;
    if (!small(a) && !small(b)) continue;
    const dx = Math.max(a.left - b.right, b.left - a.right), dy = Math.max(a.top - b.bottom, b.top - a.bottom);
    if (dx < -1 && dy < -1) { add('T3', 'ΥΨΗΛΟ', `επικαλύπτεται με ${sel(B)}`, A); continue; }
    const gap = Math.max(dx, dy);
    if ((dx < 0 || dy < 0) && gap >= 0 && gap < 8) add('T3', 'ΜΕΣΑΙΟ', `κενό ${Math.round(gap)}px ανάμεσα σε στόχους (<8, HIG: ~12)`, A);
  }
  // --- Τυπογραφία (HIG: typography — iOS προεπιλογή 17, ελάχιστο 11· αποφυγή λεπτών βαρών) ---
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const parse = (s) => { const m = s.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return { c: p.slice(0, 3), a: p.length > 3 ? p[3] : 1 }; };
  const bgOf = (el) => {                       // πρώτο μη διάφανο φόντο προς τα πάνω· εικόνα/gradient = άγνωστο
    let acc = null;
    for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.backgroundImage && cs.backgroundImage !== 'none') return null;
      const p = parse(cs.backgroundColor);
      if (p && p.a > 0) { if (p.a >= 0.99) return acc ? mix(acc, p.c) : p.c; acc = acc || p; }
    }
    return acc ? mix(acc, [255, 255, 255]) : [255, 255, 255];
  };
  const mix = (top, base) => top.c ? top.c.map((v, i) => Math.round(v * top.a + base[i] * (1 - top.a))) : top;
  let n, checked = 0, unknown = 0;
  while ((n = walker.nextNode())) {
    const el = n.parentElement;
    if (!el || !n.textContent.trim() || !visible(el) || /^(SCRIPT|STYLE|NOSCRIPT)$/.test(el.tagName)) continue;
    const cs = getComputedStyle(el), px = parseFloat(cs.fontSize), w = +cs.fontWeight;
    if (px < 11) add('Y1', 'ΥΨΗΛΟ', `κείμενο ${px}px (<11, ελάχιστο HIG)`, el);
    if (w < 400) add('Y2', 'ΜΕΣΑΙΟ', `λεπτό βάρος γραμματοσειράς ${w} (HIG: αποφυγή Light/Thin)`, el);
    if (checked < 400) {                                       // αντίθεση, με όριο για ταχύτητα
      checked++;
      const fg = parse(cs.color), bg = bgOf(el);
      if (!fg || !bg) { unknown++; continue; }
      const fgc = fg.a < 1 ? mix({ c: fg.c, a: fg.a }, bg) : fg.c;
      const L1 = lum(fgc), L2 = lum(bg), ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
      const large = px >= 18 || w >= 700;                       // HIG accessibility: ≤17px → 4.5:1· 18px+ ή έντονο → 3:1
      const need = large ? 3 : 4.5;
      if (ratio < need) add('C1', 'ΥΨΗΛΟ', `αντίθεση ${ratio.toFixed(2)}:1 (<${need}:1)`, el);
    }
  }
  if (unknown) out.push({ id: 'C0', sev: 'ΑΝΕΛΕΓΚΤΟ', what: `${unknown} κείμενα με φόντο εικόνα/gradient: έλεγξε με το μάτι`, where: '—' });
  // --- Πεδία (HIG: text-fields· κιτ: ≥16px στο κινητό για να μη γίνεται zoom στο Safari) ---
  for (const el of document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=range]),textarea,select')) {
    if (!visible(el)) continue;
    const px = parseFloat(getComputedStyle(el).fontSize);
    if (mobile && px < 16) add('F1', 'ΥΨΗΛΟ', `πεδίο ${px}px (<16, zoom Safari)`, el);
    if (el.matches('input,textarea') && !el.placeholder && !el.getAttribute('aria-label') && !el.id && !el.closest('label'))
      add('F2', 'ΜΕΣΑΙΟ', 'πεδίο χωρίς ετικέτα ή υπόδειξη', el);
    if (el.matches('input[type=text],input:not([type])') && /ποσ|amount|τηλ|phone|email|afm|αφμ/i.test((el.name || '') + (el.id || '') + (el.placeholder || '')) && !el.inputMode && !el.getAttribute('inputmode'))
      add('F3', 'ΧΑΜΗΛΟ', 'πεδίο χωρίς inputmode/type που να φέρνει σωστό πληκτρολόγιο', el);
  }
  // --- Διάταξη ---
  if (document.documentElement.scrollWidth > innerWidth + 1) add('L1', 'ΥΨΗΛΟ', `οριζόντια κύλιση (${document.documentElement.scrollWidth}>${innerWidth})`, document.documentElement);
  const meta = document.querySelector('meta[name=viewport]');
  if (mobile && meta && (/user-scalable\s*=\s*no|maximum-scale\s*=\s*1(\.0)?\b/.test(meta.content))) add('L4', 'ΥΨΗΛΟ', 'viewport κλειδώνει το zoom (προσβασιμότητα)', document.documentElement);
  const fixedBars = [...document.querySelectorAll('*')].filter((e) => { const cs = getComputedStyle(e); return cs.position === 'fixed' && visible(e) && (parseFloat(cs.bottom) === 0 || parseFloat(cs.top) === 0); });
  const html = [...document.styleSheets].map((s) => { try { return [...s.cssRules].map((r) => r.cssText).join(''); } catch (e) { return ''; } }).join('');
  if (mobile && fixedBars.length && !/safe-area-inset/.test(html)) add('L3', 'ΜΕΣΑΙΟ', 'σταθερή μπάρα χωρίς env(safe-area-inset-*) (iPhone: κρύβεται από τη μπάρα του συστήματος)', fixedBars[0]);
  // --- Κίνηση (HIG: motion — προαιρετική, σεβασμός σε Reduce Motion) ---
  if (/animation|transition/.test(html) && !/prefers-reduced-motion/.test(html)) add('M1', 'ΜΕΣΑΙΟ', 'animation/transition χωρίς prefers-reduced-motion', document.documentElement);
  // --- Κατάσταση πατήματος (HIG buttons: πάντα press state) ---
  if (!/:active/.test(html)) add('T4', 'ΜΕΣΑΙΟ', 'κανένας κανόνας :active στα CSS (κουμπιά χωρίς ένδειξη πατήματος)', document.documentElement);
  if (!/:focus-visible|:focus\b/.test(html)) add('T4', 'ΜΕΣΑΙΟ', 'κανένας κανόνας :focus/:focus-visible (πληκτρολόγιο)', document.documentElement);
  return out;
}
if (typeof module !== 'undefined') module.exports = { measure };
