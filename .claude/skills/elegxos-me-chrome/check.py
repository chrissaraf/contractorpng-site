#!/usr/bin/env python3
"""Έλεγχος πακέτου Chrome v1 (ενότητες, λίστα, πλάτη, επιστροφή ως αρχείο) και πίνακα UX-nn (E4–E8). Τυπική βιβλιοθήκη μόνο.
Χρήση: check.py paketo <πακέτο.md> | check.py ux <πίνακας.md>   (έξοδος 1 αν υπάρχει ΣΦΑΛΜΑ)"""
import re, sys

STATUSES = ("ανοιχτό", "σε εξέλιξη", "έτοιμο", "δεν γίνεται")
LIST = (("στοίχιση", "στοίχιση"), ("κομμέν", "κομμένα κείμενα"), ("κουμπιά που δεν φαίνονται", "κουμπιά που δεν φαίνονται κουμπιά"),
        ("κενά", "κενά"), ("φόρτωσης", "κατάσταση φόρτωσης/σφάλματος"), ("πρόσημα", "πρόσημα/μορφή ποσών"))


def paketo(txt):
    out = []
    if not re.match(r"ΠΑΚΕΤΟ CHROME v1 · CH-\d+ · T-\d+", txt):
        out.append(("ΣΦΑΛΜΑ", "E4: πρώτη γραμμή «ΠΑΚΕΤΟ CHROME v1 · CH-nn · T-nn»"))
    if re.search(r"<[^<>\n]{1,60}>", txt):
        out.append(("ΣΦΑΛΜΑ", "C9: έμεινε πρότυπο <…>"))
    if "Έλεγχος σφαλμάτων" not in txt:
        out.append(("ΣΦΑΛΜΑ", "E1: λείπει «Έλεγχος σφαλμάτων»"))
    m = re.search(r"Ασχήμιες και UX[^\n]*", txt)
    if not m:
        out.append(("ΣΦΑΛΜΑ", "E1: λείπει «Ασχήμιες και UX»"))
    else:
        sec = txt[m.start():]
        for key, name in LIST:
            if key not in sec:
                out.append(("ΣΦΑΛΜΑ", f"E2: λείπει από τη λίστα ασχημιών: {name}"))
        for w in ("390", "1440"):
            if w not in sec:
                out.append(("ΣΦΑΛΜΑ", f"E2: λείπει το πλάτος {w}"))
        if "screenshot" not in sec:
            out.append(("ΣΦΑΛΜΑ", "E3: το εύρημα δεν ζητά screenshot"))
        if "διαδρομή" not in sec:
            out.append(("ΣΦΑΛΜΑ", "E3: το εύρημα δεν ζητά διαδρομή μενού"))
    ret = re.search(r"^Επιστροφή:.*$", txt, re.M)
    if not ret:
        out.append(("ΣΦΑΛΜΑ", "λείπει «Επιστροφή:»"))
    elif not re.search(r"αρχει", ret.group(0), re.I) or re.search(r"επικόλλησ[ηε]\s+(την|στο)", ret.group(0)):
        out.append(("ΣΦΑΛΜΑ", "E9: η επιστροφή πρέπει να γράφεται σε αρχείο, όχι να επικολλάται"))
    return out


def ux(txt):
    out, seen, cnt = [], {}, {s: 0 for s in STATUSES}
    for ln in txt.splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) < 6 or not re.match(r"UX-\d+$", c[0]):
            continue
        id_, status, rec, proof = c[0], c[3].lower(), c[4], c[5]
        if id_ in seen:
            out.append(("ΣΦΑΛΜΑ", f"E4: διπλό {id_}"))
        seen[id_] = 1
        if status not in STATUSES:
            out.append(("ΣΦΑΛΜΑ", f"{id_}: άγνωστη κατάσταση «{c[3]}»")); continue
        cnt[status] += 1
        if status == "δεν γίνεται":
            if not re.search(r"λόγος:\s*\S", proof):
                out.append(("ΣΦΑΛΜΑ", f"{id_}: «δεν γίνεται» θέλει «λόγος: …»"))
            continue
        if not re.search(r"T-\d+", rec):
            out.append(("ΣΦΑΛΜΑ", f"E6: {id_} χωρίς παραλήπτη (T-nn)"))
        if status == "έτοιμο":
            miss = []
            if not re.search(r"commit\s+[0-9a-f]{7,40}", proof): miss.append("commit")
            if not re.search(r"test\s+\S+", proof): miss.append("test")
            if not (re.search(r"shot", proof) and "390" in proof and "1440" in proof): miss.append("shot 390,1440")
            if not re.search(r"ελεγκτής\s+\S+", proof): miss.append("ελεγκτής")
            if miss:
                out.append(("ΣΦΑΛΜΑ", f"E7: {id_} «έτοιμο» χωρίς: {', '.join(miss)}"))
    if not seen:
        out.append(("ΣΦΑΛΜΑ", "κανένα UX-nn στον πίνακα (μορφή: | UX-nn | Οθόνη | Εύρημα | Κατάσταση | Παραλήπτης | Απόδειξη |)"))
    out.append(("ΣΥΝΟΨΗ", "· ".join(f"{s}: {n}" for s, n in cnt.items())))
    return out


def main(a):
    if len(a) != 3 or a[1] not in ("paketo", "ux"):
        print(__doc__); return 2
    res = (paketo if a[1] == "paketo" else ux)(open(a[2], encoding="utf-8").read())
    for lv, m in res:
        print(f"[{lv}] {m}")
    return 1 if any(l == "ΣΦΑΛΜΑ" for l, _ in res) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
