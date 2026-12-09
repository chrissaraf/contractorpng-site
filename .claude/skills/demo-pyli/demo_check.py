#!/usr/bin/env python3
"""Στατικός έλεγχος demo (E3, E9, E11, E14, P8). Τυπική βιβλιοθήκη, μόνο ανάγνωση.
Χρήση: python3 -I demo_check.py <φάκελος>"""
import os, re, sys

BAD_DATA = re.compile(r"lorem ipsum|\btest ?\d|δοκιμή ?\d|foo ?bar|asdf", re.I)
BAD_STATE = re.compile(r"δεν υπάρχει προσαρμογέας|σκελετ[όο]ς|TODO|ΣΥΜΠΛΗΡΩΣΕ", re.I)
VERSION = re.compile(r"(έκδοση|version|build|commit)\s*[:·]?\s*([0-9a-f.\-]{3,}|\{\{[^}]+\}\}|\$\{[^}]+\})", re.I)


def files(root):
    for d, _, fs in os.walk(root):
        if any(p in d for p in ("node_modules", ".git")):
            continue
        for f in fs:
            if f.endswith((".html", ".css", ".js")):
                yield os.path.join(d, f)


def check(root):
    out, text, css = [], "", ""
    for p in files(root):
        t = open(p, encoding="utf-8", errors="ignore").read()
        text += t
        if p.endswith((".css", ".html")):
            css += t
    if not text:
        return [("ΣΦΑΛΜΑ", "κανένα HTML/CSS/JS στον φάκελο")]
    if BAD_DATA.search(text):
        out.append(("ΣΦΑΛΜΑ", "E9: δεδομένα τύπου Lorem/Test/Δοκιμή στο demo"))
    if BAD_STATE.search(text):
        out.append(("ΣΦΑΛΜΑ", "P8: ορατό «σκελετός/δεν υπάρχει προσαρμογέας/TODO»"))
    if not VERSION.search(text):
        out.append(("ΣΦΑΛΜΑ", "E14: δεν βρέθηκε ένδειξη έκδοσης/commit"))
    if not re.search(r'name=["\']viewport["\']', text):
        out.append(("ΣΦΑΛΜΑ", "E11: λείπει meta viewport"))
    for m in re.finditer(r"<(input|select|textarea)[^>]*style=[\"'][^\"']*font-size:\s*(\d+(?:\.\d+)?)px", text, re.I):
        if float(m.group(2)) < 16:
            out.append(("ΣΦΑΛΜΑ", f"E11: πεδίο με font-size {m.group(2)}px (<16px)"))
            break
    for m in re.finditer(r"(?:input|select|textarea)[^{]*\{[^}]*font-size:\s*(\d+(?:\.\d+)?)px", css, re.I):
        if float(m.group(1)) < 16:
            out.append(("ΣΦΑΛΜΑ", f"E11: κανόνας πεδίου με font-size {m.group(1)}px (<16px)"))
            break
    sizes = {s for s in re.findall(r"font-size:\s*(\d+(?:\.\d+)?)px", css, re.I)}
    if len(sizes) > 4:
        out.append(("ΠΡΟΣΟΧΗ", f"E3: {len(sizes)} διαφορετικά μεγέθη γραμμάτων ({', '.join(sorted(sizes, key=float))}), στόχος ≤4"))
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit("Χρήση: demo_check.py <φάκελος demo>")
    res = check(sys.argv[1])
    for s, m in res:
        print(f"{s}: {m}")
    print("Δεν ελέγχθηκαν: E1, E2, E4–E8, E10, E12, E13 και η εικόνα (κρίνει ο κριτής P6).")
    sys.exit(1 if any(s == "ΣΦΑΛΜΑ" for s, _ in res) else 0)
