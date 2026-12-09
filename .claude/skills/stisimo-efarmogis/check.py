#!/usr/bin/env python3
"""Έλεγχος σκελετού νέας εφαρμογής (πύλες Π0–Π1). Μόνο ανάγνωση.
Χρήση: python3 -I check.py <φάκελος εφαρμογής>   (έξοδος 1 αν υπάρχει ΣΦΑΛΜΑ)"""
import json, os, re, sys

SHAPES = ["SH-CREDIT", "SH-NAMECASE", "SH-DUPSRC", "SH-DUPOTHER", "SH-PHASES", "SH-EMPTY0", "SH-MANY",
          "SH-LONG", "SH-NEG", "SH-OLDREC", "SH-AMOUNTFMT", "SH-PERIOD", "SH-APPLIED"]


def check(app):
    out = []
    ar = os.path.join(app, "docs", "ARITHMOI.md")
    if not os.path.isfile(ar):
        out.append(("ΣΦΑΛΜΑ", "S1 λείπει το docs/ARITHMOI.md (λεξικό αριθμών)"))
    else:
        txt = open(ar, encoding="utf-8").read()
        secs = [s for s in re.split(r"^## ", txt, flags=re.M)[1:]]
        if not secs:
            out.append(("ΣΦΑΛΜΑ", "S1 το docs/ARITHMOI.md δεν έχει καμία ενότητα «## κωδικός · όνομα»"))
        for s in secs:
            title = s.splitlines()[0].strip()
            for field in ("Ορισμός", "Συνάρτηση", "Θέσεις", "Παραδείγματα"):
                if not re.search(r"^- \*\*" + field + r":\*\*", s, re.M):
                    out.append(("ΣΦΑΛΜΑ", f"S1 «{title}»: λείπει το πεδίο {field}"))
            ex = re.findall(r"^\s+- .*→.*$", s, re.M)
            if len(ex) < 2:
                out.append(("ΣΦΑΛΜΑ", f"S2 «{title}»: χρειάζονται ≥2 παραδείγματα «δοσμένο → αναμενόμενο» (βρέθηκαν {len(ex)})"))
            if "[ΣΥΜΠΛΗΡΩΣΕ" in s:
                out.append(("ΣΦΑΛΜΑ", f"S3 «{title}»: έχει ανοιχτό [ΣΥΜΠΛΗΡΩΣΕ…]· η λειτουργία δεν χτίζεται πριν κλείσει"))
    gate = False
    pj = os.path.join(app, "package.json")
    if os.path.isfile(pj):
        try:
            gate = "gate" in json.load(open(pj, encoding="utf-8")).get("scripts", {})
        except ValueError:
            pass
    mk = os.path.join(app, "Makefile")
    if os.path.isfile(mk) and re.search(r"^gate:", open(mk, encoding="utf-8").read(), re.M):
        gate = True
    if os.path.isfile(os.path.join(app, "gate.sh")) or os.path.isfile(os.path.join(app, "tests", "gate.py")):
        gate = True
    if not gate:
        out.append(("ΣΦΑΛΜΑ", "S4 δεν υπάρχει εντολή `gate` (package.json scripts.gate, Makefile gate:, gate.sh ή tests/gate.py)"))
    blob = ""
    tdir = os.path.join(app, "tests")
    for root, _, names in os.walk(tdir):
        if "shapes" in root.lower() or any("shapes" in n.lower() for n in names):
            for n in names:
                if "shapes" in root.lower() or "shapes" in n.lower():
                    try:
                        blob += open(os.path.join(root, n), encoding="utf-8", errors="ignore").read()
                    except OSError:
                        pass
    if not blob:
        out.append(("ΣΦΑΛΜΑ", "S5 λείπει το tests/shapes (φάκελος ή αρχείο με τα άσχημα σχήματα δεδομένων)"))
    else:
        miss = [s for s in SHAPES if s not in blob]
        if miss:
            out.append(("ΣΦΑΛΜΑ", "S5 στα shapes λείπουν οι κωδικοί: " + ", ".join(miss) + " (γράψε τους ή «ΔΕΝ ΑΦΟΡΑ — λόγος»)"))
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        print("Χρήση: check.py <φάκελος εφαρμογής>"); sys.exit(2)
    found = check(sys.argv[1])
    for sev, msg in found:
        print(f"[{sev}] {msg}")
    print(f"== {sum(1 for s, _ in found if s == 'ΣΦΑΛΜΑ')} σφάλματα")
    sys.exit(1 if any(s == "ΣΦΑΛΜΑ" for s, _ in found) else 0)
