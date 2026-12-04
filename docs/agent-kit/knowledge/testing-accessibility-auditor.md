---
agent: testing-accessibility-auditor
researched: 27/11/2026
pedio: apple-hig
---
# Γνώση: testing-accessibility-auditor
## Κρίσιμα (εισάγεται αυτόματα)
- Αυτόματος έλεγχος: `@axe-core/playwright` με `new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']).analyze()` και `expect(results.violations).toEqual([])`· τα tags επαληθεύονται στην εγκατεστημένη έκδοση axe.
- Τρέξε σε 390px και 1440px, σε κάθε κατάσταση (ανοιχτό μενού, διάλογος, φόρμα με σφάλμα, κενός και γεμάτος πίνακας)· το axe πιάνει μόνο ένα μέρος των προβλημάτων, ο υπόλοιπος έλεγχος είναι χειροκίνητος.
- Στόχοι αφής (2.5.8 AA): ≥24×24 CSS px ή 24px απόσταση από γειτονικό στόχο (το axe έχει κανόνα target-size)· στόχος εφαρμογής 44px· μέτρηση με `boundingBox()` στο Playwright.
- Χρώμα: αντίθεση κειμένου 4.5:1 (3:1 μεγάλο) και 3:1 για όρια/εικονίδια· η κατάσταση (σφάλμα, ενεργό εργαλείο) να μην βασίζεται μόνο στο χρώμα.
- Focus: ορατό σε κάθε στοιχείο, δεν κρύβεται από κολλημένη μπάρα/μενού (2.4.11 AA)· τεστ με Tab σε όλη τη ροή.
- Ετικέτες: κάθε πεδίο με `<label>`, κουμπί-εικονίδιο με `aria-label` στα ελληνικά, `lang="el"` στο html.
- Toggle εργαλείων (Bold, Italic): `aria-pressed`· toolbar με ένα tab stop και βέλη (roving tabindex)· μενού δράσεων με `aria-haspopup`/`aria-expanded` και κλείσιμο με Esc, επιστροφή εστίασης στο κουμπί.
- Σφάλματα φόρμας: περίληψη/μήνυμα συνδεδεμένο με πεδίο (`aria-describedby`), εστίαση στο πρώτο σφάλμα, διατήρηση τιμών.
- Σύρσιμο: υπάρχει εναλλακτική με απλό κλικ (2.5.7)· καμία ανάγκη επανεισαγωγής ήδη δοσμένων στοιχείων (3.3.7).
- Zoom/reflow: στα 390px χωρίς οριζόντια κύλιση σελίδας· πεδία 16px (αλλιώς zoom iOS).
## Λεπτομέρειες
- Playwright docs: παράδειγμα AxeBuilder με wcag2a/aa/21a/21aa· το `wcag22aa` βρέθηκε σε τρίτη πηγή (Tessl) και πρέπει να επαληθευτεί στα tags του axe [Π1].
- 2.5.8: 24×24 με εξαιρέσεις (απόσταση, ενσωματωμένο, ουσιώδες)· axe κανόνας target-size [Π2]. Ο Roselli προειδοποιεί για «εχθρική συμμόρφωση» (ελάχιστο δεν σημαίνει καλό) [Π2].
- APG toolbar: aria-pressed στα toggle, roving tabindex, Tab μπαίνει/βγαίνει από το toolbar [Π3].
- WCAG 2.2: 9 νέα κριτήρια (5/10/2023)· AA: 2.4.11, 2.5.7, 2.5.8· Α: 3.2.6, 3.3.7 [Π4].
- Μέγεθος αφής πλατφορμών: Apple 44pt, Android 48dp με 8dp [Π5].
## Προτάσεις βελτίωσης του prompt του agent
- Πρόσθεσε έτοιμο Playwright snippet (axe + έλεγχος boundingBox ≥24/44 + έλεγχος overflow `scrollWidth>clientWidth` σε 390px).
- Πρόσθεσε λίστα χειροκίνητων ελέγχων (Tab, Esc, zoom 200%, κατάσταση χωρίς χρώμα).
- Πρόσθεσε «αναφέρω τι δεν μπορεί να πιάσει το axe» σε κάθε αναφορά.
## Πηγές
| Κωδ | URL | Τι πήρα | Πώς διαβάστηκε |
|---|---|---|---|
| Π1 | playwright.dev/docs/accessibility-testing, npmjs.com/@axe-core/playwright, tessl.io/registry/testland/axe-a11y | AxeBuilder, tags | μόνο αποσπάσματα αναζήτησης |
| Π2 | w3.org/WAI/WCAG22/Understanding/target-size-minimum, dequeuniversity.com/rules/axe/4.8/target-size, adrianroselli.com 2023/12 | 2.5.8 | μόνο αποσπάσματα αναζήτησης |
| Π3 | w3.org/WAI/ARIA/apg/patterns/toolbar, developer.mozilla.org toolbar_role | toolbar | μόνο αποσπάσματα αναζήτησης |
| Π4 | w3.org/WAI/standards-guidelines/wcag/new-in-22 | νέα κριτήρια | μόνο αποσπάσματα αναζήτησης |
| Π5 | support.google.com/accessibility/android/answer/7101858 | 48dp/8dp | μόνο αποσπάσματα αναζήτησης |
## Δεν διαβάστηκε / ΑΝΑΠΑΝΤΗΤΟ
- Καμία σελίδα πλήρως (WebFetch αποτυχία DNS στο w3.org). ΑΝΑΠΑΝΤΗΤΟ: όρια αντίθεσης 1.4.3/1.4.11 και «focus appearance» δεν ερευνήθηκαν (τιμές 4.5:1/3:1 από γνώση, όχι από πηγή αυτής της έρευνας)· πλήρης λίστα tags axe.
