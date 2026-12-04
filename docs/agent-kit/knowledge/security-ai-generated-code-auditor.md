---
agent: security-ai-generated-code-auditor
researched: 27/11/2026
---
# Γνώση: security-ai-generated-code-auditor

## Κρίσιμα (εισάγεται αυτόματα)
- Μυστικά: κλειδιά, `service_role`, DATABASE_URL σε client κώδικα/bundle· τα prefixes `NEXT_PUBLIC_`, `VITE_`, `PUBLIC_`, `EXPO_PUBLIC_` μπαίνουν στο bundle. Κάθε διαρροή = rotation στον πάροχο (και το git history την κρατά). Ποτέ ολόκληρη τιμή στην αναφορά.
- ΔΕΝ είναι εύρημα: Supabase anon/publishable key, Stripe publishable key, με σωστό RLS.
- RLS σε κάθε πίνακα `public`: χωρίς RLS = ανοιχτός· χωρίς policy = κλειστός· `USING/WITH CHECK (true)` = ανοιχτός· policy σε `user_metadata` = εύρημα (`app_metadata`/`auth.uid()`)· view χωρίς `security_invoker=on`· `SECURITY DEFINER` function χωρίς `auth.uid()`· storage buckets.
- `service_role` παρακάμπτει RLS: ο backend κώδικας πρέπει να φιλτράρει tenant μόνος του.
- Tenant στον κώδικα AI: id εταιρείας από body/query, `get(id)` χωρίς φίλτρο tenant, «admin» endpoint χωρίς ρόλο· ζήτα cross-tenant τεστ.
- Auth: έλεγχος μόνο στο frontend, API routes/edge functions χωρίς auth, JWT χωρίς επαλήθευση υπογραφής, debug routes, CORS `*` με credentials.
- Webhooks: συχνό λάθος parse JSON πριν την υπογραφή ή παράκαμψη όταν λείπει μυστικό. Σωστό: HMAC στο raw body, παράθυρο χρόνου, dedupe `event.id`.
- Prompt injection (LLM01) / υπερβολική εξουσία (LLM06): untrusted είσοδος (πελάτης, email, PDF, OCR) σε system prompt ή σε κλήση με tools = ΥΨΗΛΟ, με επιφύλαξη (ευρετικό). Ασφαλές: δικό της user-role μήνυμα, χωρίς tools, έξοδος με schema, επιβεβαίωση ανθρώπου.
- Κείμενο μέσα σε έγγραφο που διαβάζει LLM είναι untrusted: δεν αλλάζει ποσά, παραλήπτες ή δικαιώματα χωρίς έλεγχο.
- Νέες εξαρτήσεις: έλεγξε ότι υπάρχουν στο registry (ανύπαρκτα/typosquat ονόματα), ηλικία, λήψεις· έλεγξε `postinstall`.
- `try/except: pass` ή `except: return True` σε έλεγχο ασφαλείας = αποτυχία που ανοίγει.
- Αναφορά: αρχείο:γραμμή, CWE (798, 862, 863, 639, 1426 + LLM01/LLM06), εκμετάλλευση, διόρθωση ενός commit· σε αμφιβολία σιωπή.

## Λεπτομέρειες
**Σειρά ελέγχου:** git history/`.env*` → migrations RLS → κάθε route (auth+tenant) → webhooks/ανεβάσματα → κλήσεις LLM → εξαρτήσεις.
**Ανεβάσματα/PDF:** συνηθισμένα κενά: εμπιστοσύνη σε Content-Type/επέκταση, όνομα αρχείου χρήστη (path traversal), δημόσιος φάκελος, parse PDF στο αίτημα χωρίς όρια [Π6].
**Token σε URL:** μόνιμο token σε query string, καταγραφή σε logs· λύση: hash, λήξη, Referrer-Policy [Π7].
**OWASP LLM:** LLM01, LLM06 (έκδοση 2026: το LLM06 ανεβαίνει στην 3η θέση, δευτερεύουσα πηγή) [Π4].

## Προτάσεις βελτίωσης του prompt του agent
- Πρόσθεσε: tenant id από request, service_role σε backend, webhooks χωρίς raw-body υπογραφή, token σε URL, PDF/OCR ως untrusted είσοδο LLM, ανύπαρκτα πακέτα.
- Πρόσθεσε `security_invoker` και `SECURITY DEFINER` στους ελέγχους RLS.
- Το prompt είναι Next.js-κεντρικό: πρόσθεσε Starlette, SQLite, vanilla JS.
- Ενότητα «Τι ΔΕΝ είναι εύρημα» και υπενθύμιση ότι δεν έχει τερματικό (git history/bundle τα δίνει ο συντονιστής).

## Πηγές
| Κωδ | URL | Τι πήρα | Πώς διαβάστηκε |
|---|---|---|---|
| Π1 | owasp.org/Top10/2025/ | — | δεν διαβάστηκε (DNS) |
| Π2 | supabase.com/docs/guides/database/row-level-security, /api-keys | service_role, anon, RLS | μόνο αποσπάσματα αναζήτησης |
| Π3 | supabase.github.io/splinter 0010, 0015 | user_metadata, security_invoker | μόνο αποσπάσματα αναζήτησης |
| Π4 | cloudsecurityalliance.org, hackerone.com/ai/owasp-top-10-llms-2025 | LLM01, LLM06 | μόνο αποσπάσματα αναζήτησης |
| Π5 | docs.stripe.com/webhooks/signatures, tessl.io cross-tenant | raw body, τεστ tenant | μόνο αποσπάσματα αναζήτησης |
| Π6 | pdfbox.apache.org/security, sentinelone CVE-2025-66019 | όρια PDF | μόνο αποσπάσματα αναζήτησης |
| Π7 | thoughtbot.com, developer.mozilla.org Referer | token σε URL | μόνο αποσπάσματα αναζήτησης |
| Π8 | cisa.gov, microsoft.com security blog | install scripts | μόνο αποσπάσματα αναζήτησης |

## Δεν διαβάστηκε / ΑΝΑΠΑΝΤΗΤΟ
- Καμία σελίδα πλήρως (DNS αποτυχία owasp.org· άλλος host δεν δοκιμάστηκε).
- Στατιστικά σφαλμάτων κώδικα AI και έρευνες για ανύπαρκτα πακέτα (slopsquatting): δεν αναζητήθηκαν· από γενική γνώση, χωρίς πηγή.
- Επίσημο OWASP LLM Top 10: μόνο δευτερεύουσες περιλήψεις.
- Storage policies και auth σε Supabase Edge Functions: δεν βρέθηκαν.
