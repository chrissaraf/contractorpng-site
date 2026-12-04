---
name: cross-browser
description: Έλεγχος εφαρμογής σε Chromium, Firefox και WebKit (Safari), σε κινητό 390, υπολογιστή 1440, Android και iPhone. Φόρτωσέ το σε κάθε αλλαγή εμφάνισης πριν από merge ή screenshots στον Χρήστη.
---

# Cross-browser έλεγχος

**Κανόνας (Χρήστος 28/11/2026):** οι εφαρμογές δουλεύουν τέλεια και **εκτός λογισμικών Apple**. Κάθε αλλαγή εμφάνισης (οθόνη, φόρμα, λίστα, μενού, modal, πεδίο ώρας/ημερομηνίας)
ελέγχεται σε **Chromium (Chrome/Edge/Android), Firefox και WebKit (Safari/iPhone)**. Browser που δεν ελέγχθηκε γράφεται **«δεν ελέγχθηκε»**, ποτέ ως πράσινος.

## Πώς
1. Στήσε την εφαρμογή τοπικά ή στο CI με ψεύτικα δεδομένα (demo/seed). Ποτέ live.
2. Τρέξε: `npm i --no-save playwright && npx playwright install --with-deps chromium firefox webkit` και μετά
   `node .claude/skills/cross-browser/check.js --base http://127.0.0.1:PORT --paths "/,/demo/owner#prog" --out /tmp/cb --shots`
3. Στο CI: αντίγραψε το `cross-browser.yml.example` σε `.github/workflows/cross-browser.yml` (αλλαγή στο `.github` μόνο με ρητό «ναι» του Χρήστη).
   Τρέχει **μόνο** σε PR με ετικέτα `crossbrowser` ή χειροκίνητα, για λίγα λεπτά Actions· σε δέσμες, ένα τρέξιμο ανά δέσμη.
4. Το `check.js` είναι **μόνο ανάγνωση**. Δεν πατά αποθήκευση. Ροές με πατήματα (φόρμες, Πίσω, modal) τις τρέχει ο `e2e-runner` ή ο `gr-elegktis-othonon` με το ίδιο σετ browsers.

## Τι μετρά
| Σοβ. | Έλεγχος |
|---|---|
| ΥΨΗΛΟ | σφάλμα σελίδας (`pageerror`/`console.error`), απάντηση ≥400, αποτυχία φόρτωσης |
| ΥΨΗΛΟ | οριζόντια κύλιση |
| ΥΨΗΛΟ | πεδίο ώρας/ημερομηνίας με περιεχόμενο που ξεχειλίζει (locale en-US: «08:00 AM» στο Safari/Firefox) |
| ΜΕΣΑΙΟ | πεδία <16px στο κινητό (ζουμ iOS), κομμένο κείμενο |
| ΧΑΜΗΛΟ | στόχοι αφής <44px, πεδία χωρίς ετικέτα |

Προφίλ: κινητό 390 και υπολογιστής 1440 σε κάθε browser, επιπλέον Pixel 7 (Chromium) και iPhone 14 (WebKit). Το Firefox δεν υποστηρίζει mobile emulation: μετρά μόνο το πλάτος 390.

## Όρια (πες τα στην αναφορά)
- Ο WebKit του Playwright **δεν είναι το πραγματικό Safari**: πιάνει τα περισσότερα προβλήματα διάταξης αλλά όχι όλα (π.χ. γραμμή διευθύνσεων iOS, πληκτρολόγιο, safe-area). Πριν από μεγάλη κυκλοφορία, δοκιμή σε πραγματικό iPhone ή Safari.
- Δεν αντικαθιστά τον `gr-elegktis-othonon` (Λ1–Λ12) ούτε τον `e2e-runner`: προσθέτει τους browsers.
- Στο cloud του Claude δεν υπάρχει WebKit/Firefox· τρέχει στο GitHub Actions (ubuntu).

## Τεστ αποδοχής (γνωστά λάθη που το skill ΠΡΕΠΕΙ να πιάνει)
1. Πεδίο ώρας «08:00 AM» που ξεχειλίζει σε Safari/Firefox (τρέχει σε locale en-US): ΥΨΗΛΟ.
2. Οριζόντια κύλιση στα 390px σε οποιονδήποτε browser: ΥΨΗΛΟ.
3. Σελίδα με service worker που κολλά στο WebKit Linux: το check.js τη φορτώνει με `serviceWorkers:'block'` και γράφει ότι PWA/offline «δεν ελέγχθηκε».
Αν ο Χρήστης βρει λάθος browser που το skill δεν έπιασε, προστίθεται εδώ ως νέα περίπτωση και στο check.js, στο ίδιο PR.

## Ποιότητα skill
Τελευταίος έλεγχος: 4/12/2026 (συντονιστής). Επόμενος: όταν βρεθεί λάθος που δεν πιάστηκε ή αλλάξει ο browser/Playwright.
