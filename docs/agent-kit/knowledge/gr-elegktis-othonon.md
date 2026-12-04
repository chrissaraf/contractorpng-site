---
agent: gr-elegktis-othonon
researched: 27/11/2026
pedio: apple-hig
---
# Γνώση: gr-elegktis-othonon

## Κρίσιμα (εισάγεται αυτόματα)
- Η λίστα ελέγχει εμφάνιση και αριθμούς, όχι ΡΟΕΣ. Τρέχε και την ενότητα «Κ. Ροές και λογική» (Λεπτομέρειες)· ό,τι δεν έτρεξε = NEEDS WORK.
- Crawl: πάτα κάθε clickable (όχι Διαγραφή/Άδειασμα/Συγχώνευση) και γράψε «ετικέτα · URL πριν · URL μετά · dialog/μενού». Ίδια ετικέτα σε ίδιου τύπου οθόνες = ίδιος προορισμός [Π3].
- Πίσω: μετά από κάθε πλοήγηση ή φόρμα πάτα Πίσω (browser/κινητό). Σωστό: προηγούμενη οθόνη με ίδια καρτέλα/φίλτρο/κύλιση. Λάθος: έξοδος από την εφαρμογή, κενή οθόνη, χαμένα δεδομένα [Π5, Π8].
- F5 και άμεσο άνοιγμα URL (deep link) σε κάθε οθόνη με φίλτρο/καρτέλα: ίδια κατάσταση ή δηλωμένη προεπιλογή, ποτέ κολλημένη/κενή οθόνη [Π8].
- Μενού/popover: κλείνει με επιλογή, πλοήγηση, Esc, κλικ έξω, Tab-έξω· δεν μένει ανοιχτό στη νέα οθόνη. Esc επιστρέφει focus στο κουμπί [Π2, Π1].
- Modal: focus μέσα, Tab/Shift+Tab δεν βγαίνει, Esc κλείνει, κλείσιμο επιστρέφει focus στο trigger [Π1]. Το A13 (Tab βγαίνει) είναι αποτυχία αυτού.
- Modal μέσα σε modal: Esc/κλικ έξω κλείνει ΜΟΝΟ το πάνω, το κάτω κρατά δεδομένα και focus στο δικό του trigger· γνωστό λάθος: Esc κλείνει όλα [Π11].
- Απώλεια δεδομένων: γράψε στη φόρμα → Esc/Άκυρο/κλικ έξω/Πίσω/F5. Σιωπηλή απώλεια = ΥΨΗΛΟ (A11)· beforeunload μόνο με αλλαγές και θέλει προηγούμενη αλληλεπίδραση [Π15, Π9].
- Επικάλυψη: με ορατή ειδοποίηση (10 δευτ.) άνοιξε επόμενη φόρμα· `elementFromPoint` στο κέντρο κάθε πεδίου/κουμπιού πρέπει να είναι το ίδιο (A6/A7).
- Αριθμοί: Σ(γραμμών πίνακα) = KPI = API = PDF, με παγίδες (έργο 2 φάσεων, οντότητα μόνο με έναν τύπο οφειλής)· αριθμητής «N» = N ορατές γραμμές (B1–B4) [Π10].
- Σε κάθε κλικ του crawl: `pageerror`, `console.error`, `response.status()≥400` με το κλικ που τα προκάλεσε [Π14].
- Στόχοι: όριο έργου 44px κινητό· κάτω από 24×24px χωρίς κενό = λάθος και σε desktop (A14) [Π4].

## Λεπτομέρειες
**Μέθοδος.** Tours Whittaker: Landmark (βασικά χαρακτηριστικά, πολλές διαδρομές προς αυτά) και Back Alley (σπάνια, π.χ. οθόνες που ο A/B δεν βρήκε) [Π6]. Κάθε tour = συνεδρία με charter «Εξερεύνησε <οθόνη> / με <δεδομένα, viewport> / για να βρεις <πού πάει κάθε πάτημα>», 60–90΄, σύντομη αναφορά [Π7]. SFDPOT (Bach, από γνώση) = τι να αλλάζεις: δομή, λειτουργία, δεδομένα, διεπαφές, πλατφόρμα, λειτουργίες, χρόνος.
**Μοντέλο καταστάσεων.** Οθόνη/μενού/modal = κατάσταση, πάτημα = μετάβαση [Π10]. 0-switch: κάθε μετάβαση μία φορά· 1-switch: κάθε ζεύγος διαδοχικών (άνοιξε μενού → Πίσω· άνοιξε modal → F5) (ορισμός από γνώση). Τα bugs A/B είναι ζεύγη: μενού × πλοήγηση, ειδοποίηση × φόρμα.
**Κριτήρια.** Nielsen: έλεγχος/ελευθερία (Άκυρο, Πίσω, Αναίρεση), συνέπεια, πρόληψη σφαλμάτων/προεπιλογές [Π9]. WCAG 3.3.4: διαγραφή/αλλαγή δεδομένων αναιρείται ή επιβεβαιώνεται [Π13]. 3.2.3: ίδια σειρά πλοήγησης (επιτρέπεται άνοιγμα υπομενού)· 3.2.4: ίδια λειτουργία αναγνωρίσιμη παντού, όχι απαραίτητα ίδιο κείμενο [Π3]· το έργο ζητά και ίδιο κείμενο («Στοιχεία» vs «Αποθήκευση στοιχείων»).

### Προτεινόμενη ενότητα «Κ. Ροές και λογική» (σε 390 και 1440, δεδομένα Β0)
1. Crawl προορισμών· σύγκριση ίδιων ετικετών στην οικογένεια.
2. Πίσω/Μπρος για κάθε προορισμό: ίδια καρτέλα/φίλτρο/κύλιση. Με ανοιχτό modal το Πίσω κλείνει το modal ή δεν χάνει δεδομένα, ποτέ δεν βγάζει από την εφαρμογή.
3. F5 και deep link: κατέγραψε τι γίνεται και αν συμφωνεί με άλλες οθόνες.
4. Μενού: ανοιχτό μετά πλοήγηση = ΥΨΗΛΟ· ενεργό στοιχείο = τρέχουσα οθόνη· κινητό = ίδια στοιχεία με desktop ή τεκμηριωμένη διαφορά (A4).
5. Πληκτρολόγιο: μενού-κουμπί Enter/Space/Κάτω ανοίγει με focus στο 1ο στοιχείο, Esc κλείνει [Π2]· tabs: ενεργή καρτέλα στο Tab, αυτόματη ή χειροκίνητη ενεργοποίηση σταθερά σε όλες [Π12]· modal όπως Κρίσιμα.
6. Αποθήκευση: επιστροφή από όπου ήρθες + ένδειξη· διπλό κλικ δεν διπλογράφει· Άκυρο/Esc/Πίσω με αλλαγές → ερώτηση ή πρόχειρο.
7. Ίδια ροή (Νέο → Αποθήκευση → επιστροφή) σε συνεργάτες/προμηθευτές/πελάτες/προσωπικό με ίδιο αποτέλεσμα.

### Playwright
```js
// Crawl clickable → πίνακας προορισμών
const skip=/διαγραφ|άδειασμα|συγχών/i, sel='a,button,[role=button],[role=tab]';
const n=await page.locator(sel).count(), rows=[];
for(let i=0;i<n;i++){ await page.goto(START); const el=page.locator(sel).nth(i);
  const label=(await el.innerText()).trim().slice(0,40);
  if(!await el.isVisible()||skip.test(label)) continue;
  const errs=[]; page.once('pageerror',e=>errs.push(e.message));
  await el.click({timeout:2000}).catch(()=>{});
  rows.push({label,url:page.url(),dlg:await page.locator('[role=dialog]:visible').count(),errs}); }
console.table(rows);
```
```js
// Πίσω: ίδια κατάσταση;
await page.getByRole('tab',{name:TAB}).click(); await page.evaluate(()=>scrollTo(0,600));
const y0=await page.evaluate(()=>scrollY); await page.getByRole('link',{name:ROW}).click();
await page.goBack();   // null = δεν υπήρχε ιστορικό [Π5]
expect(await page.evaluate(()=>scrollY)).toBeCloseTo(y0,-1);
await expect(page.getByRole('tab',{name:TAB,selected:true})).toBeVisible();
```
```js
// Μενού: Esc, focus, ανοιχτό μετά πλοήγηση
const b=page.getByRole('button',{name:'Περισσότερα'}); await b.click();
await page.keyboard.press('Escape'); await expect(b).toBeFocused();
await b.click(); await page.getByRole('link',{name:ROW}).first().click();
await expect(page.locator('[role=menu]:visible')).toHaveCount(0);
```
Το `response` πιάνει 4xx/5xx, το `requestfailed` όχι [Π14]. Το bfcache μπορεί να παρακάμψει lifecycle του `goBack`· περίμενε ορατό στοιχείο, όχι `waitUntil` [Π5].

## Προτάσεις βελτίωσης του prompt του agent
1. Πρόσθεσε την ενότητα Κ και πίνακα «Χάρτης προορισμών» στην αναφορά.
2. NEEDS WORK αν δεν έγιναν crawl/Πίσω/F5/modal-σε-modal στην οικογένεια.
3. Στο Ε: Σ(γραμμών)=KPI και αριθμητής=ορατές γραμμές. Στο Α: στόχοι ≥24px και σε desktop.
4. Δώσε charter και tours (Landmark/Back Alley).
5. Σοβαρότητες: μενού ανοιχτό μετά πλοήγηση, Πίσω που χάνει δεδομένα, Esc που κλείνει όλα τα modals = ΥΨΗΛΟ· χαμένα δεδομένα φόρμας = ΚΡΙΣΙΜΟ.

## Πηγές
| Κωδ | URL | Τι πήρα | Πώς διαβάστηκε |
|---|---|---|---|
| Π1 | www.w3.org/WAI/ARIA/apg/patterns/dialogmodal/ | Tab, Esc, focus στο trigger | μόνο αποσπάσματα αναζήτησης |
| Π2 | w3.org/WAI/ARIA/apg/patterns/menu-button | Enter/Space/Down ανοίγουν· Esc/Tab δεν επιβεβαιώθηκαν | μόνο αποσπάσματα αναζήτησης |
| Π3 | www.w3.org/WAI/WCAG22/Understanding/consistent-identification | 3.2.3, 3.2.4 | μόνο αποσπάσματα αναζήτησης |
| Π4 | www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html | 2.5.8: 24×24 ή κενό | μόνο αποσπάσματα αναζήτησης |
| Π5 | grafana.com/docs/k6/latest/javascript-api/k6-browser/page/goback/ , playwright.dev/java/docs/navigations | goBack null, bfcache | μόνο αποσπάσματα αναζήτησης (δευτερεύουσες) |
| Π6 | learn.microsoft.com/nl-nl/archive/blogs/james_whittaker/tour-of-the-month-the-landmark-tour | tours | μόνο αποσπάσματα αναζήτησης |
| Π7 | www.infoq.com/articles/session-based-test-management | SBTM, charter | μόνο αποσπάσματα αναζήτησης |
| Π8 | developer.chrome.com/blog/history-api-scroll-restoration | scrollRestoration, popstate | μόνο αποσπάσματα αναζήτησης |
| Π9 | www.nngroup.com/articles/ten-usability-heuristics/ | heuristics 3,4,5 | μόνο αποσπάσματα αναζήτησης |
| Π10 | www.cs.umd.edu/~atif/pubs/YuanMemonTSE2010.pdf | GUI ως FSM | μόνο αποσπάσματα αναζήτησης |
| Π11 | uit.stanford.edu/accessibility/testing/manual-checks/dialogs , bugs.jqueryui.com/ticket/5752 | focus, Esc κλείνει όλα | μόνο αποσπάσματα αναζήτησης |
| Π12 | w3.org/WAI/ARIA/apg/patterns/tabs/ | ενεργοποίηση καρτελών | μόνο αποσπάσματα αναζήτησης |
| Π13 | www.w3.org/WAI/WCAG21/Understanding/error-prevention-legal-financial-data | 3.3.4, 2.4.3 | μόνο αποσπάσματα αναζήτησης |
| Π14 | www.checklyhq.com/blog/how-to-monitor-javascript-logs-and-exceptions-with-playwright | γεγονότα Playwright | μόνο αποσπάσματα αναζήτησης |
| Π15 | developer.mozilla.org/en-US/docs/Web/API/Window/beforeunload_event | beforeunload | μόνο αποσπάσματα αναζήτησης |

## Δεν διαβάστηκε / ΑΝΑΠΑΝΤΗΤΟ
- WebFetch: ENOTFOUND για www.w3.org και playwright.dev (πρέπει να επιτραπούν host). Καμία πλήρης σελίδα.
- Από γνώση, ανεπιβεβαίωτα: Esc/Tab του menu, βέλη/Home/End των tabs, N-switch, SFDPOT, PROOF.
- Ο κώδικας δεν εκτελέστηκε· προσαρμογή START/TAB/ROW.
- Καμία πηγή για κατάσταση μετά ανανέωση ή Πίσω κινητού με modal.
