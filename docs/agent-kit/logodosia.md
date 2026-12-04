# Λογοδοσία agents και συντονιστή

Οι κανόνες είναι στο `CLAUDE.agent-kit.md` (ενότητα «Λογοδοσία»). Εδώ είναι οι εντολές και η ροή. Όλα γράφονται σε αρχεία της εφαρμογής, χωρίς
δεδομένα εταιρείας ή πελατών.

## Ροή μιας εργασίας

1. **Κάρτα εργασίας** (συντονιστής, πριν ξεκινήσει ο υπεύθυνος): id, υπεύθυνος, ελεγκτής, κλάση S/M/L.
2. **Παράδοση:** ο υπεύθυνος γράφει «ΠΑΡΑΔΟΣΗ ΓΙΑ ΕΛΕΓΧΟ» με γεγονότα. Ποτέ «έτοιμο».
3. **Έλεγχος:** ο ελεγκτής παίρνει το diff και τα αποτελέσματα ελέγχων, όχι τη δήλωση του υπευθύνου.
4. **Καταγραφή** (συντονιστής):
   ```
   python3 .claude/hooks/agent-kit-learn.py epidoseis event --kind task --task T-0312-1 --agent tdd-guide --role owner --class M --budget under --checked yes
   python3 .claude/hooks/agent-kit-learn.py epidoseis event --kind task --task T-0312-1 --agent testing-reality-checker --role checker --class M --budget under --checked yes
   python3 .claude/hooks/agent-kit-learn.py epidoseis event --kind caught --task T-0312-1 --agent tdd-guide      # λάθος που πιάστηκε νωρίς
   python3 .claude/hooks/agent-kit-learn.py epidoseis event --kind fix_round --task T-0312-1 --agent tdd-guide  # κάθε γύρος διόρθωσης
   ```
5. **Λάθος από τον χρήστη:** `vivlio add` την ίδια ώρα, κλείσιμο με κανόνα + τεστ στο ίδιο PR (`vivlio close`).
6. **Κάθε εβδομάδα** (στη σύνοψη): `epidoseis release` (μπόνους μετά από 7 ημέρες) και `epidoseis table`.

## Είδη γεγονότων (`--kind`)

| Είδος | Πότε |
|---|---|
| `task` | μία φορά ανά υπεύθυνο και ελεγκτή (θέλει `--class --budget --checked`) |
| `caught` | λάθος που βρήκε ελεγκτής ή CI πριν φτάσει στον χρήστη |
| `fix_round` | κάθε γύρος διόρθωσης |
| `reached_user` · `checker_wrong` | γράφονται από το `vivlio add` (υπεύθυνος και ελεγκτής) |
| `false_ready` | ο συγγραφέας δήλωσε «ελέγχθηκε» και δεν ίσχυε |
| `hidden_error` | ο συγγραφέας ήξερε το λάθος και δεν το έγραψε (`vivlio add --hidden`) |
| `clean7` | γράφεται μόνο από το `epidoseis release` |

## Αρχεία

- `docs/agent-kit/vivlio-lathon.md`: βιβλίο λαθών (γενικευμένο). Κλείνει μόνο με κανόνα και τεστ.
- `docs/control/epidoseis.jsonl`: γεγονότα επιδόσεων. Δεν περιέχει δεδομένα εταιρείας, μόνο ονόματα agents και κωδικούς εργασιών.
- `.claude/agent-kit-activity.jsonl` (τοπικό, με το `guard`): βήματα και tokens ανά agent, και σήμανση `selfgrade`.

## Όρια (να μη λέμε περισσότερα απ' όσα κάνει)

- Η σήμανση `selfgrade` είναι ευρετική (λέξεις). Πιάνει τη ρητή δήλωση, όχι κάθε διατύπωση. Ο πραγματικός φραγμός είναι ο ανεξάρτητος ελεγκτής.
- Το όριο tokens δεν κόβει agent στη μέση: μετριέται μετά. Το όριο βημάτων μπαίνει στην ανάθεση.
- Το παραδοτέο που ελέγχει ο συντονιστής για λογαριασμό του (π.χ. δική του αλλαγή σε οδηγίες) θέλει επίσης ελεγκτή: ο πίνακας δεν βρίσκει τα λάθη που δεν βλέπει κανείς άλλος.
