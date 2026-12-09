---
name: make-odigos
description: Όταν στήνεις, ελέγχεις ή κοστολογείς scenario στο Make, ή διαλέγεις ανάμεσα σε Make, n8n, Apps Script και Claude. Βασίζεται στο Βιβλίο 5 Make.
---

# Make: πώς στήνω scenario που δεν καίει credits ούτε χάνει δεδομένα

Έκδοση: skill 1.3 · βιβλίο 1.3 · έλεγχος 09/12/2026

19 κεφάλαια. Βιβλίο: /mnt/project-files/edra/vivlia/05-make.md (κεφ. = αριθμοί του βιβλίου). Το skill κρατά κανόνες απόφασης· πίνακες, όρια και πηγές είναι στο βιβλίο. Μην απαντάς τιμές ή όρια από μνήμη: άνοιξε το κεφάλαιο (οι τιμές και τα credits αλλάζουν, π.χ. AI credits από 10/12/2026).

## Κανόνες (με ID)
- **MK1 Προϋπολογισμός credits πριν στήσεις (κεφ. 1):** credits/μήνα = εκτελέσεις × (1 trigger + modules × bundles). Το trigger χρεώνεται και χωρίς δεδομένα· search 1· action 1 ανά bundle· iterator 1 + 1 ανά bundle κατάντη· router/filters/subscenario modules δωρεάν.
- **MK2 Πλάνο (κεφ. 1, 15):** Free = 1.000 credits, 2 ενεργά scenarios, ελάχιστο 15′, 5′ εκτέλεση, ιστορικό 7 ημέρες. Polling κάθε 15′ ≈ 2.880 credits/μήνα, άρα δεν χωράει στο Free. Ελάχιστο 1′ από Core.
- **MK3 Instant αντί για polling (κεφ. 3, 4):** όπου υπάρχει webhook/instant trigger προτίμησέ το· όριο 100 runs/λεπτό, payload webhook 5 MB, mailhook 25 MB· webhook με API key (κεφαλίδα x-make-apikey) και IP restrictions, data structure για επικύρωση.
- **MK4 Δομή ροής (κεφ. 2, 5):** τα bundles περνούν με τη σειρά· router με fallback route ή If-else + Merge όταν οι διαδρομές ξαναενώνονται· Repeater για επανάληψη· το φίλτρο πριν από το ακριβό module.
- **MK5 Πίνακες (κεφ. 6):** iterator μόνο όταν χρειάζεται (κοστίζει κατάντη)· aggregator για να γυρίσεις σε ένα bundle· search modules ως 3.200 αντικείμενα ή 5 MB.
- **MK6 Data stores (κεφ. 7):** χώρος = μηνιαία credits ÷ 1000 MB (ελάχιστο 1 MB)· όχι ως βάση κύριων δεδομένων· κάθε store με data structure (χωρίς, κρατά μόνο κλειδί)· στο Free 1 MB.
- **MK7 HTTP/OAuth (κεφ. 8):** Make an API call όταν λείπει module· κλειδιά μόνο σε connection/Keys, ποτέ στο scenario ή στο μήνυμα.
- **MK8 Error handling (κεφ. 10, 11):** κάθε module που καλεί εξωτερικό σύστημα έχει handler· προσωρινό σφάλμα → Retry/incomplete executions (backoff 1′,10′,10′,30′,30′,30′,3h,3h)· κενά δεδομένα → Skip/φίλτρο· διπλή εγγραφή → έλεγχος πριν γράψεις. Handlers στην οθόνη: Skip, Retry, Resume, Commit, Rollback (τα Break/Ignore είναι παλιά ονόματα). ΠΡΟΣΟΧΗ: σε νέο scenario το «Store incomplete executions» είναι «No» από προεπιλογή· ενεργοποίησέ το στο γρανάζι για να δουλέψει το Retry (επαληθεύτηκε ζωντανά 9/12/2026).
- **MK9 Ιχνηλασιμότητα (κεφ. 12):** δοκιμή με Run once πριν ενεργοποιήσεις· ιστορικό/replay κρατιέται μόνο όσες ημέρες δίνει το πλάνο· blueprint export ως αντίγραφο ασφαλείας.
- **MK10 AI και MCP (κεφ. 13, 14):** AI μέσω «Make's AI Provider» χρεώνεται με tokens· ό,τι εκθέτεις ως tool στο Claude μέσω MCP toolbox έχει σαφή inputs/outputs scenario και κανένα ευαίσθητο output.
- **MK11 Οργάνωση (κεφ. 15):** ρόλοι (Owner, Admin, Member, Accountant, App Developer, Guest)· ομάδες/ρόλοι ομάδας από Teams· custom functions/roles/SSO μόνο Enterprise.
- **MK12 Επιλογή εργαλείου (κεφ. 16):** δες τον πίνακα του βιβλίου· εργασίες με κώδικα/πολύ όγκο/self-host → n8n ή κώδικας· μόνο Google Workspace χωρίς εξωτερικά → Apps Script· κρίση σε κείμενο → Claude. Κανόνας αβεβαιότητας: ό,τι το βιβλίο γράφει «ΔΕΝ επαληθεύτηκε» το λες ως τέτοιο.

## Τεστ αποδοχής (σωστή απάντηση που πρέπει να δίνει)
1. «Βάζω scenario κάθε 15′ στο Free» → Όχι, ~2.880 credits/μήνα > 1.000 (MK1, MK2).
2. «Το router κοστίζει credits ανά διαδρομή;» → Όχι, είναι δωρεάν· κοστίζουν τα modules μετά (MK1, MK4).
3. «Κάθε 5′ πολλά polling για νέο email» → κόστος 8.640 credits/μήνα μόνο το trigger· προτίμησε instant/mailhook (MK3).
4. «Το API call πέφτει κάποιες φορές· τι handler;» → Retry/incomplete executions με backoff, όχι Ignore (MK8).
5. «Βάζω το κλειδί API μέσα στο HTTP module ως κείμενο» → Όχι, connection/Keys (MK7).
6. «Θέλω custom function στο Pro» → Enterprise μόνο (MK11).
7. «Έβαλα Retry αλλά δεν ξαναδοκιμάζει» → έλεγξε Store incomplete executions στις ρυθμίσεις, είναι No από προεπιλογή (MK8).

## Όρια
Βασίζεται στο Βιβλίο 5 έκδοση 1.3. Δεν δημιουργήθηκε ούτε έτρεξε scenario στη δοκιμή· πεδία διαβάστηκαν για HTTP, ρυθμίσεις, scheduling, Gmail Search emails (Limit max 500, φίλτρα Sender/Subject/Date/Size) και Sheets Search Rows (αρχικά πεδία)· πεδία των άλλων modules και οι οθόνες Analytics, Users, Audit logs, Payments δεν διαβάστηκαν (βλ. παράρτημα κεφ. 19).

## Συγχρονισμός με το βιβλίο
Κάθε αλλαγή του βιβλίου ενημερώνει στην ίδια κίνηση το skill, με ίδιο αριθμό έκδοσης και ίδια κεφάλαια, και ξανατρέχει τα τεστ αποδοχής.

Τελευταίος έλεγχος: 09/12/2026