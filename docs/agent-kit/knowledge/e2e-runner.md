---
agent: e2e-runner
researched: 27/11/2026
---
# Γνώση: e2e-runner

## Κρίσιμα (εισάγεται αυτόματα)
- Locators: role, text, test id (`getByRole`…) αντί CSS/XPath. Strict mode αποτυγχάνει σε 2 ταιριάσματα· διόρθωσε τον locator, όχι `.first()` για να περάσει.
- Όχι sleeps/`waitForTimeout`: auto-wait και web-first assertions (`expect(locator).toBeVisible()`).
- Ανεξάρτητα tests: δικό τους context και δεδομένα, καμία εξάρτηση από σειρά.
- Retry = σήμα, όχι λύση: πέρασμα μόνο στο retry αναφέρεται ως flaky. Στο gate `forbidOnly` και, αν υπάρχει στην έκδοση, αποτυχία σε flaky-pass (επαλήθευσε στα docs).
- Κόκκινα που υπάρχουν και στο main: κάθε ένα με ιδιοκτήτη, αιτία, προθεσμία. Ποτέ σιωπηλό skip ή `continue-on-error` για πράσινο CI.
- Quarantine μόνο με έγκριση του συντονιστή: τρέχει συνεχώς ξεχωριστά, βγαίνει από required, ιδιοκτήτης και προθεσμία, όριο πλήθους, έξοδος μετά από συνεχόμενα περάσματα χωρίς retries.
- Trace `on-first-retry`, screenshot/video στην αποτυχία, artifacts στο CI.
- Visual: baselines στο ίδιο περιβάλλον με το CI, ενημέρωση μόνο με επισκόπηση διαφοράς, μάσκες για δυναμικό περιεχόμενο.
- Δεδομένα που ενεργοποιούν παραλλαγές (2 φάσεις, μακρύ όνομα, 0, κενό), viewports 390 και 1440.
- Διάταξη ως assertions (overflow, σπάσιμο γραμμής, πλάτος στηλών), όχι μόνο screenshots.
- Test που μόνο «φορτώνει η σελίδα» δεν καλύπτει τη ροή· εξωτερικά APIs mock.

## Λεπτομέρειες
- Playwright: strict locators, actionability auto-wait (δεν περιμένει ασύγχρονα δεδομένα/animations), context ανά test [Π1]. Κοινοτικά: `forbidOnly: !!CI`, `trace: 'on-first-retry'` [Π2]. Το `failOnFlakyTests` μόνο σε mirror, ανεπιβεβαίωτο [Π2].
- Google 2016: ~1,5% flaky εκτελέσεις, ~84% των pass→fail αφορούν flaky· μεγάλα tests πιο ευάλωτα [Π3].
- Retries κρύβουν bugs· quarantine: ιδιοκτήτης, ημερομηνία, υπογραφή αποτυχίας, όριο (Fowler ~8 tests/1 εβδομάδα, GitLab 3 μήνες, ενδεικτικά) [Π4].
- Baseline ανά browser/πλατφόρμα, docker image σταθερής έκδοσης, update με επισκόπηση [Π5].
- Πυραμίδα vs τρόπαιο: εξαρτάται από πού ζουν τα bugs [Π6]. Για μας (κρίση): λίγα σταθερά e2e, υπολογισμοί σε `node --test`.

## Προτάσεις βελτίωσης του prompt του agent
- «Πολιτική κόκκινων»: κόκκινο στο main = εύρημα με ιδιοκτήτη/προθεσμία· αναφορά πλήθους κόκκινων και retry-περασμάτων σε κάθε τρέξιμο.
- Playwright αντί «Agent Browser preferred» (όπως τα CLAUDE.md)· αφαίρεση ή διάκριση του `e2e`.
- Κανόνας δεδομένων παραλλαγών και μετρήσεων 390/1440.
- Quarantine μόνο με έγκριση, αναφορά στον συντονιστή.

## Πηγές
| Κωδ | URL | Τι πήρα | Πώς διαβάστηκε |
|---|---|---|---|
| Π1 | playwright.dev/docs/best-practices, betterstack.com | locators, auto-wait, isolation | μόνο αποσπάσματα αναζήτησης |
| Π2 | playwright.dev/docs/test-configuration, mintlify.com/microsoft/playwright | trace, forbidOnly | μόνο αποσπάσματα αναζήτησης |
| Π3 | testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html | ποσοστά flaky | μόνο αποσπάσματα αναζήτησης |
| Π4 | devops.com, oneuptime.com, handbook.gitlab.com | retries, quarantine | μόνο αποσπάσματα αναζήτησης |
| Π5 | playwright.dev/docs/test-snapshots, argos-ci.com | baselines | μόνο αποσπάσματα αναζήτησης |
| Π6 | martinfowler.com/articles/2021-test-shapes.html, web.dev ta-strategies | σχήματα tests | μόνο αποσπάσματα αναζήτησης |

## Δεν διαβάστηκε / ΑΝΑΠΑΝΤΗΤΟ
- WebFetch: playwright.dev, martinfowler.com ENOTFOUND, δεν ξαναδοκιμάστηκαν. Καμία σελίδα πλήρης.
- Άρθρο Fowler για non-determinism μόνο δευτερογενώς. Ακριβή flags Playwright ανεπιβεβαίωτα.
