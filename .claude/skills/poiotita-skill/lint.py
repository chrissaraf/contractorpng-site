#!/usr/bin/env python3
"""Μηχανικός έλεγχος ποιότητας ενός skill (όσα μετρούνται χωρίς κρίση). Μόνο ανάγνωση.
Χρήση: python3 lint.py φάκελος-skill [άλλος-φάκελος …]   (έξοδος = πλήθος ΣΦΑΛΜΑΤΩΝ· οι ΠΑΡΑΤΗΡΗΣΕΙΣ δεν μετρούν)"""
import os, re, sys

TRIGGER = re.compile(r"φόρτωσ|όταν|οταν|κάθε|ανά|πριν|μετά|use when|every|χρησιμοποί|trigger", re.I)
TUTORIAL = re.compile(r"^#{1,4}\s*(τι είναι|what is|εισαγωγή|introduction)\b", re.I | re.M)
NEVER = re.compile(r"\b(ποτ[έε]|μην|δεν επιτρέπεται|απαγορεύεται|never|do not|don't)\b", re.I)
WHEN_IN_BODY = re.compile(r"^#{1,4}\s*(πότε (να )?(το )?(χρησιμοποι|φορτ)|when to use)", re.I | re.M)
VAGUE = re.compile(r"(να είσαι προσεκτικός|προσοχή στα σφάλματα|be careful|consider edge cases|best practices)", re.I)
AUX = {"readme.md", "changelog.md", "installation_guide.md", "contributing.md", "license", "license.md"}


def lint(folder):
    out = []
    sk = os.path.join(folder, "SKILL.md")
    if not os.path.exists(sk):
        return [("ΣΦΑΛΜΑ", "λείπει το SKILL.md")]
    txt = open(sk, encoding="utf-8").read()
    fm = re.match(r"---\n(.*?)\n---\n", txt, re.S)
    body = txt[fm.end():] if fm else txt
    desc = re.search(r"^description:\s*(.+)$", fm.group(1), re.M).group(1) if fm and re.search(r"^description:\s*\S", fm.group(1), re.M) else ""
    if not desc:
        out.append(("ΣΦΑΛΜΑ", "χωρίς description: το Claude δεν θα ξέρει πότε να το φορτώσει"))
    else:
        if not TRIGGER.search(desc):
            out.append(("ΣΦΑΛΜΑ", "το description δεν λέει ΠΟΤΕ φορτώνεται (π.χ. «Φόρτωσέ το όταν …»)· το σώμα διαβάζεται μόνο ΑΦΟΥ φορτωθεί"))
        if len(desc) < 70:
            out.append(("ΠΑΡΑΤΗΡΗΣΗ", f"πολύ σύντομο description ({len(desc)} χαρ.): πρόσθεσε τις καταστάσεις και τις λέξεις που θα το ενεργοποιούν"))
    # Επίσημα όρια (platform.claude.com, agent-skills best-practices, 10/12/2026)
    name = re.search(r"^name:\s*(.+?)\s*$", fm.group(1), re.M).group(1).strip("\"'") if fm and re.search(r"^name:\s*\S", fm.group(1), re.M) else ""
    if name and (len(name) > 64 or not re.fullmatch(r"[a-z0-9-]+", name)):
        out.append(("ΣΦΑΛΜΑ", f"όνομα «{name}»: μέχρι 64 χαρακτήρες, μόνο a-z, 0-9 και παύλες"))
    if name and re.search(r"claude|anthropic", name):
        out.append(("ΣΦΑΛΜΑ", f"όνομα «{name}»: οι λέξεις claude/anthropic είναι δεσμευμένες"))
    if len(desc) > 1024:
        out.append(("ΣΦΑΛΜΑ", f"description {len(desc)} χαρ.: το όριο είναι 1.024"))
    if re.search(r"<[A-Za-z/][^>]*>", desc) or (name and re.search(r"<[A-Za-z/][^>]*>", name)):
        out.append(("ΣΦΑΛΜΑ", "XML tags (<...>) στο name ή description δεν επιτρέπονται"))
    if len(body.splitlines()) > 500:
        out.append(("ΣΦΑΛΜΑ", f"σώμα {len(body.splitlines())} γραμμές: το όριο είναι 500· πέρνα το υπόλοιπο σε αρχεία αναφοράς"))
    if WHEN_IN_BODY.search(body):
        out.append(("ΣΦΑΛΜΑ", "ενότητα «Πότε να χρησιμοποιηθεί» μέσα στο σώμα: πήγαινέ την στο description (διαβάζεται πριν φορτωθεί το skill)"))
    if TUTORIAL.search(body):
        out.append(("ΠΑΡΑΤΗΡΗΣΗ", "ενότητα «Τι είναι/Εισαγωγή»: το Claude ξέρει τα βασικά· κράτα μόνο ό,τι δεν ξέρει (αποφάσεις, παγίδες, δικοί μας κανόνες)"))
    lines = txt.count("\n")
    if lines > 300:
        out.append(("ΠΑΡΑΤΗΡΗΣΗ", f"{lines} γραμμές: φορτώνεται ολόκληρο σε κάθε χρήση· σπάσ' το σε κύριο κείμενο και αρχεία αναφοράς που διαβάζονται μόνο όταν χρειάζονται"))
    if not NEVER.search(body):
        out.append(("ΠΑΡΑΤΗΡΗΣΗ", "καμία απαγόρευση («ποτέ/μην … γιατί …»): οι ειδικές παγίδες είναι η μισή αξία ενός skill"))
    if VAGUE.search(body):
        out.append(("ΠΑΡΑΤΗΡΗΣΗ", "γενικόλογη προειδοποίηση («να είσαι προσεκτικός», «best practices»): γράψε τι ακριβώς πάει στραβά και γιατί"))
    if not re.search(r"^- \*\*[A-Za-zΑ-Ωα-ω]+\d+\b|^\| ?[A-Za-zΑ-Ωα-ω]+\d+ ?\|", body, re.M):
        out.append(("ΠΑΡΑΤΗΡΗΣΗ", "κανόνες χωρίς ID (π.χ. T1, N7): δεν παραπέμπονται στις αναφορές ούτε ελέγχονται"))
    for f in sorted(os.listdir(folder)):
        if f.lower() in AUX:
            out.append(("ΠΑΡΑΤΗΡΗΣΗ", f"βοηθητικό αρχείο {f} μέσα στο skill: ό,τι δεν το χρειάζεται ο agent μένει εκτός"))
        elif f != "SKILL.md" and os.path.isfile(os.path.join(folder, f)) and f not in txt:
            out.append(("ΣΦΑΛΜΑ", f"το αρχείο {f} δεν αναφέρεται από το SKILL.md: ορφανό, ο agent δεν θα το φορτώσει ποτέ"))
    return out


def main(argv):
    errs = 0
    for folder in argv:
        found = lint(folder.rstrip("/"))
        print(f"== {folder}: {sum(1 for s, _ in found if s == 'ΣΦΑΛΜΑ')} σφάλματα, {sum(1 for s, _ in found if s != 'ΣΦΑΛΜΑ')} παρατηρήσεις")
        for sev, msg in found:
            print(f"  [{sev}] {msg}")
            errs += sev == "ΣΦΑΛΜΑ"
    return errs


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) if len(sys.argv) > 1 else print(__doc__) or 2)
