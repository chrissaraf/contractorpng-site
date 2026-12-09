#!/usr/bin/env python3
"""Έλεγχος «πακέτου Chrome» πριν σταλεί, και ανάλυση της επιστροφής. Μόνο ανάγνωση.
Χρήση:
  python3 -I check.py mitroo <αρχείο μητρώου>  (έξοδος 1 αν κάποιος T-nn/CH-nn ορίζεται δύο φορές)
  python3 -I check.py message <φάκελος εφαρμογής> <αρχείο μηνύματος> [--mitroo <αρχείο μητρώου>]  (έξοδος 1 αν υπάρχει ΣΦΑΛΜΑ)
  python3 -I check.py parse <αρχείο μηνύματος> <αρχείο επιστροφής>       (σύντομη σύνοψη, έξοδος 1 αν ΑΠΟΤΥΧΙΑ/ΣΤΟΠ)"""
import os, re, sys, unicodedata
from urllib.parse import urlparse

REQUIRED = ["Στόχος", "Διεύθυνση", "Λογαριασμός", "Μόνο ανάγνωση", "Απαγορευμένα κουμπιά", "Βήματα", "Στοπ", "Επιστροφή"]
# Λέξεις ενεργειών που αλλάζουν δεδομένα· σε «Μόνο ανάγνωση: ΝΑΙ» δεν επιτρέπονται σε βήμα.
WRITE_STEMS = ["υποβολ", "οριστικοπ", "διαγραφ", "πληρωμ", "αποστολ", "αποθηκευ", "δημοσιευ", "εγκριση", "εκδοση", "submit", "delete", "pay", "send"]
SECRET = re.compile(r"sk-ant-|sk_live|sk_test|password\s*[:=]|κωδικ\w*\s*[:=]\s*\S+|api[_-]?key\s*[:=]\s*\S+|Bearer\s+[A-Za-z0-9._-]{12,}", re.I)
LOCAL = ("localhost", "127.0.0.1", "[::1]")
SKIP_DIRS = {".git", "node_modules", "reports", "palia", "dist", "build", ".claude"}
EXTS = (".html", ".js", ".ts", ".tsx", ".jsx", ".py", ".json", ".md", ".txt", ".yml", ".yaml", ".sh", ".css", ".jinja", ".j2")


def fold(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("ς", "σ")


def repo_text(app):
    chunks = []
    for root, dirs, names in os.walk(app):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in names:
            if n.endswith(EXTS):
                p = os.path.join(root, n)
                try:
                    if os.path.getsize(p) < 3_000_000:
                        chunks.append(open(p, encoding="utf-8", errors="ignore").read())
                except OSError:
                    pass
    return "\n".join(chunks)


def field(txt, name):
    m = re.search(r"^" + re.escape(name) + r"\s*:\s*(.*)$", txt, re.M)
    return m.group(1).strip() if m else None


def steps_of(txt):
    return re.findall(r"^(Β\d+)\.\s*(.+)$", txt, re.M)


HEAD = re.compile(r"^ΠΑΚΕΤΟ CHROME v1 · (CH-\d{2,}) · (T-\d{2,})\s*$")
RHEAD = re.compile(r"^ΕΠΙΣΤΡΟΦΗ CHROME v1 · (CH-\d{2,})\s*$", re.M)


def registry(path):
    """Μητρώο αριθμών (πίνακας markdown): επιστρέφει ({CH}, {T}) που υπάρχουν."""
    t = open(path, encoding="utf-8").read()
    return set(re.findall(r"\bCH-\d{2,}\b", t)), set(re.findall(r"\bT-\d{2,}\b", t))


DEF = re.compile(r"^(?:\|\s*|-\s*)((?:CH|T)-\d{2,})\s*(?:\||·)", re.M)


def mitroo_check(path):
    """Μηχανικός έλεγχος μητρώου: κάθε αριθμός T-nn/CH-nn ορίζεται ΜΙΑ φορά (γραμμή «- CH-nn · …» ή γραμμή πίνακα «| CH-nn |»).
    Επιστρέφει λίστα προβλημάτων (κενή = ΟΚ). Λεπτομέρειες εκτελέσεων γράφονται ως εσοχή «  - …», όχι ως νέος ορισμός."""
    t = open(path, encoding="utf-8").read()
    seen, out = {}, []
    for m in DEF.finditer(t):
        seen[m.group(1)] = seen.get(m.group(1), 0) + 1
    for k, n in sorted(seen.items()):
        if n > 1:
            out.append(f"R6 ο αριθμός {k} ορίζεται {n} φορές στο μητρώο· διάλεξε τον επόμενο ελεύθερο")
    return out


def check(app, msg, mitroo=None):
    out = []
    txt = msg
    first = txt.lstrip().splitlines()[0] if txt.strip() else ""
    hm = HEAD.match(first)
    if not hm:
        out.append(("ΣΦΑΛΜΑ", "C12 η πρώτη γραμμή πρέπει να είναι «ΠΑΚΕΤΟ CHROME v1 · CH-nn · T-nn» (αριθμός Chrome και αριθμός thread από το μητρώο)"))
    elif mitroo:
        chs, ts = registry(mitroo)
        if hm.group(1) not in chs:
            out.append(("ΣΦΑΛΜΑ", f"C12 ο αριθμός {hm.group(1)} δεν υπάρχει στο μητρώο· γράψε πρώτα τη γραμμή του"))
        if hm.group(2) not in ts:
            out.append(("ΣΦΑΛΜΑ", f"C12 ο αριθμός thread {hm.group(2)} δεν υπάρχει στο μητρώο"))
    for f in REQUIRED:
        if not re.search(r"^" + re.escape(f) + r"\s*:", txt, re.M):
            out.append(("ΣΦΑΛΜΑ", f"C1 λείπει το υποχρεωτικό πεδίο «{f}»"))
    if SECRET.search(txt):
        out.append(("ΣΦΑΛΜΑ", "C2 το μήνυμα μοιάζει να περιέχει κωδικό ή κλειδί· κωδικοί/κλειδιά ποτέ στο μήνυμα"))
    repo = fold(repo_text(app))
    url = field(txt, "Διεύθυνση") or ""
    for u in re.findall(r"https?://[^\s)»>,]+", url) or ([] if not url else [url]):
        pu = urlparse(u)
        host = (pu.hostname or "").lower()
        if not host:
            out.append(("ΣΦΑΛΜΑ", f"C3 άκυρη διεύθυνση «{u}»")); continue
        if host not in LOCAL and fold(host) not in repo:
            out.append(("ΣΦΑΛΜΑ", f"C3 ο host «{host}» δεν υπάρχει πουθενά στο repo (README, app.json, κώδικας)· δεν μαντεύουμε διευθύνσεις"))
        path = pu.path.rstrip("/")
        if path and path != "" and fold(path) not in repo:
            out.append(("ΣΦΑΛΜΑ", f"C3 η διαδρομή «{path}» δεν υπάρχει στον κώδικα του repo (ροή που δεν υπάρχει;)"))
    if not url:
        pass
    readonly = (field(txt, "Μόνο ανάγνωση") or "").upper().startswith("ΝΑΙ")
    forb = [x.strip() for x in re.split(r"[,;]", field(txt, "Απαγορευμένα κουμπιά") or "") if x.strip() and not x.strip().startswith("<")]
    if readonly and len(forb) < 2:
        out.append(("ΣΦΑΛΜΑ", "C4 γράψε τουλάχιστον 2 απαγορευμένα κουμπιά (π.χ. Υποβολή, Διαγραφή)"))
    steps = steps_of(txt)
    if not steps:
        out.append(("ΣΦΑΛΜΑ", "C5 δεν βρέθηκαν βήματα «Β1. …»"))
    if len(steps) > 12:
        out.append(("ΣΦΑΛΜΑ", f"C5 {len(steps)} βήματα· το πολύ 12 ανά πακέτο (σπάσε σε δύο)"))
    for sid, body in steps:
        if "Αναμένεται:" not in body:
            out.append(("ΣΦΑΛΜΑ", f"C5 {sid}: λείπει «Αναμένεται: …» (τι πρέπει να φαίνεται)"))
        for b in re.findall(r"«([^»]+)»", body):
            if any(fold(b) == fold(x) or fold(x) in fold(b) for x in forb):
                out.append(("ΣΦΑΛΜΑ", f"C6 {sid}: το κουμπί «{b}» είναι στα απαγορευμένα"))
            elif fold(b) not in repo and "(νέο)" not in body:
                out.append(("ΣΦΑΛΜΑ", f"C6 {sid}: η ετικέτα «{b}» δεν υπάρχει στον κώδικα· έλεγξε το πραγματικό κείμενο ή σημείωσε (νέο)"))
        action = body.split("Αναμένεται:")[0]
        if readonly:
            for st in WRITE_STEMS:
                if st in fold(action):
                    out.append(("ΣΦΑΛΜΑ", f"C4 {sid}: ενέργεια εγγραφής («{st}…») ενώ το πακέτο είναι μόνο ανάγνωση"))
                    break
    ret = field(txt, "Επιστροφή") or ""
    if hm and ("ΕΠΙΣΤΡΟΦΗ CHROME v1 · " + hm.group(1)) not in ret:
        out.append(("ΣΦΑΛΜΑ", f"C7 το πεδίο Επιστροφή πρέπει να ζητά πρώτη γραμμή «ΕΠΙΣΤΡΟΦΗ CHROME v1 · {hm.group(1)}»"))
    elif not hm and "ΕΠΙΣΤΡΟΦΗ CHROME v1" not in ret:
        out.append(("ΣΦΑΛΜΑ", "C7 το πεδίο Επιστροφή πρέπει να ζητά τη μορφή «ΕΠΙΣΤΡΟΦΗ CHROME v1 · CH-nn»"))
    stop = field(txt, "Στοπ") or ""
    if not all(k in fold(stop) for k in ("captcha", "2fa", "κωδικ")):
        out.append(("ΣΦΑΛΜΑ", "C8 το Στοπ πρέπει να αναφέρει captcha, 2FA και κωδικό"))
    for ph in re.findall(r"<[^>\n]{2,60}>", txt):
        out.append(("ΣΦΑΛΜΑ", f"C9 απέμεινε πρότυπο {ph}"))
    return out


def parse(msg, ret):
    out = []
    if SECRET.search(ret):
        out.append(("ΣΦΑΛΜΑ", "R1 η επιστροφή μοιάζει να περιέχει κωδικό/κλειδί· ΜΗΝ τη χρησιμοποιήσεις, ο Χρήστης αλλάζει το κλειδί"))
    mh = HEAD.match(msg.lstrip().splitlines()[0]) if msg.strip() else None
    rh = RHEAD.search(ret)
    if not rh:
        out.append(("ΣΦΑΛΜΑ", "R2 η επιστροφή δεν έχει πρώτη γραμμή «ΕΠΙΣΤΡΟΦΗ CHROME v1 · CH-nn»· ΑΠΟΡΡΙΠΤΕΤΑΙ, ζήτα την ξανά με τον αριθμό"))
    elif mh and rh.group(1) != mh.group(1):
        out.append(("ΣΦΑΛΜΑ", f"R5 η επιστροφή είναι για {rh.group(1)} αλλά το πακέτο είναι {mh.group(1)}· δεν ανήκει σε αυτό το thread/πακέτο, ΑΠΟΡΡΙΠΤΕΤΑΙ"))
    got = {}
    for m in re.finditer(r"^(Β\d+)\s*[·|]\s*(ΟΚ|ΑΠΟΤΥΧΙΑ|ΔΕΝ ΕΓΙΝΕ)\s*(?:[·|]\s*(.*))?$", ret, re.M):
        got[m.group(1)] = (m.group(2), (m.group(3) or "").strip())
    for sid, _ in steps_of(msg):
        if sid not in got:
            out.append(("ΣΦΑΛΜΑ", f"R3 λείπει γραμμή για το {sid}"))
    for sid, (st, note) in got.items():
        if st == "ΑΠΟΤΥΧΙΑ":
            out.append(("ΑΠΟΤΥΧΙΑ", f"{sid} · {note[:200]}"))
        elif st == "ΔΕΝ ΕΓΙΝΕ":
            out.append(("ΠΡΟΣΟΧΗ", f"{sid} δεν έγινε · {note[:200]}"))
    m = re.search(r"^ΣΤΟΠ\s*:\s*(.*)$", ret, re.M)
    if not m:
        out.append(("ΣΦΑΛΜΑ", "R4 λείπει η γραμμή «ΣΤΟΠ: όχι/ναι · λόγος»"))
    elif m.group(1).strip().lower().startswith(("ναι", "yes")):
        out.append(("ΣΤΟΠ", m.group(1).strip()[:200]))
    return out, got


def main(argv):
    argv = list(argv)
    mit = None
    if "--mitroo" in argv:
        i = argv.index("--mitroo"); mit = argv[i + 1]; del argv[i:i + 2]
    if len(argv) == 4 and argv[1] == "message":
        res = check(argv[2], open(argv[3], encoding="utf-8").read(), mit)
        for lvl, m in res:
            print(f"[{lvl}] {m}")
        print("ΚΑΘΑΡΟ: το μήνυμα μπορεί να σταλεί" if not res else f"{len(res)} ευρήματα· διόρθωσε πριν το στείλεις")
        return 1 if res else 0
    if len(argv) == 4 and argv[1] == "parse":
        res, got = parse(open(argv[2], encoding="utf-8").read(), open(argv[3], encoding="utf-8").read())
        ok = sum(1 for s, _ in got.values() if s == "ΟΚ")
        print(f"Βήματα: {len(got)} · ΟΚ {ok} · ΑΠΟΤΥΧΙΑ {sum(1 for s, _ in got.values() if s == 'ΑΠΟΤΥΧΙΑ')} · ΔΕΝ ΕΓΙΝΕ {sum(1 for s, _ in got.values() if s == 'ΔΕΝ ΕΓΙΝΕ')}")
        for lvl, m in res:
            print(f"[{lvl}] {m}")
        return 1 if any(l in ("ΣΦΑΛΜΑ", "ΑΠΟΤΥΧΙΑ", "ΣΤΟΠ") for l, _ in res) else 0
    if len(argv) == 3 and argv[1] == "mitroo":
        res = mitroo_check(argv[2])
        for m in res:
            print(f"[ΣΦΑΛΜΑ] {m}")
        print("ΜΗΤΡΩΟ ΟΚ: κανένας διπλός αριθμός" if not res else f"{len(res)} προβλήματα")
        return 1 if res else 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
