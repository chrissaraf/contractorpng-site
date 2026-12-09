#!/usr/bin/env python3
"""Πακέτο νέας εφαρμογής (skill stisimo-efarmogis): σκελετός + λεξικό αριθμών + πύλες + Chrome ανά φάση + gate.
Χρήση:
  python3 -I nea.py init <κενός φάκελος> --name "<όνομα εφαρμογής>" [--staging <url>] [--live <url>]
  python3 -I nea.py verify <φάκελος εφαρμογής>      (έξοδος 1 αν υπάρχει ΣΦΑΛΜΑ)
Το init δεν γράφει ποτέ σε φάκελο που έχει ήδη αρχεία. Δεν συνδέεται πουθενά, δεν κάνει deploy, χωρίς κόστος."""
import importlib.util, os, re, shutil, stat, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("stis_check", os.path.join(HERE, "check.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)

FILES = [  # (πηγή μέσα στο skill, προορισμός)
    ("paketo/README.md", "README.md"),
    ("paketo/PYLES.md", "docs/PYLES.md"),
    ("paketo/CHROME-ANA-FASI.md", "docs/chrome/CHROME-ANA-FASI.md"),
    ("paketo/decisions.md", "docs/control/decisions.md"),
    ("ARITHMOI.template.md", "docs/ARITHMOI.md"),
    ("shapes.md", "tests/shapes/shapes.md"),
    ("paketo/gate.sh", "gate.sh"),
]
REQUIRED = [d for _, d in FILES]


def init(dest, name, staging=None, live=None):
    if os.path.exists(dest) and [f for f in os.listdir(dest) if f != ".git"]:
        raise SystemExit(f"ΣΤΟΠ: ο φάκελος {dest} δεν είναι κενός· το init δεν γράφει πάνω σε υπάρχουσα εφαρμογή")
    os.makedirs(dest, exist_ok=True)
    for src, dst in FILES:
        txt = open(os.path.join(HERE, src), encoding="utf-8").read()
        txt = txt.replace("{{ΕΦΑΡΜΟΓΗ}}", name)
        txt = txt.replace("{{STAGING_URL}}", staging or "[ΣΥΜΠΛΗΡΩΣΕ: διεύθυνση staging]")
        txt = txt.replace("{{LIVE_URL}}", live or "[ΣΥΜΠΛΗΡΩΣΕ: διεύθυνση live]")
        if dst == "docs/ARITHMOI.md":
            old = "- **Ορισμός:** μία πρόταση, χωρίς «ή»."
            assert old in txt, "το πρότυπο ARITHMOI άλλαξε"
            txt = txt.replace(old, "- **Ορισμός:** [ΣΥΜΠΛΗΡΩΣΕ: μία πρόταση, χωρίς «ή»]")
        p = os.path.join(dest, dst)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(txt)
        if dst == "gate.sh":
            os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return REQUIRED


def verify(app):
    out = []
    for dst in REQUIRED:
        if not os.path.isfile(os.path.join(app, dst)):
            out.append(("ΣΦΑΛΜΑ", f"πακέτο: λείπει το {dst}"))
    gs = os.path.join(app, "gate.sh")
    if os.path.isfile(gs) and not os.access(gs, os.X_OK):
        out.append(("ΣΦΑΛΜΑ", "πακέτο: το gate.sh δεν είναι εκτελέσιμο"))
    out += S.check(app)
    for dst in ("docs/chrome/CHROME-ANA-FASI.md", "docs/PYLES.md"):
        p = os.path.join(app, dst)
        if os.path.isfile(p):
            n = len(re.findall(r"\[ΣΥΜΠΛΗΡΩΣΕ", open(p, encoding="utf-8").read()))
            if n:
                out.append(("ΠΑΡΑΤΗΡΗΣΗ", f"{dst}: {n} ανοιχτά [ΣΥΜΠΛΗΡΩΣΕ] (διευθύνσεις/αποδείξεις)"))
    return out


def main(argv):
    if len(argv) >= 3 and argv[1] == "init":
        args = argv[3:]
        opt = {}
        for i in range(0, len(args) - 1, 2):
            opt[args[i]] = args[i + 1]
        if "--name" not in opt:
            print(__doc__); return 2
        files = init(argv[2], opt["--name"], opt.get("--staging"), opt.get("--live"))
        print(f"Δημιουργήθηκε πακέτο με {len(files)} αρχεία στο {argv[2]}. Επόμενο: συμπλήρωσε το docs/ARITHMOI.md με τον χρήστη (Π0).")
        return 0
    if len(argv) == 3 and argv[1] == "verify" and os.path.isdir(argv[2]):
        res = verify(argv[2])
        for lvl, m in res:
            print(f"[{lvl}] {m}")
        print(f"== {sum(1 for l, _ in res if l == 'ΣΦΑΛΜΑ')} σφάλματα")
        return 1 if any(l == "ΣΦΑΛΜΑ" for l, _ in res) else 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
