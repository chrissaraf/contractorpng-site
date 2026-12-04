---
agent: security-appsec-engineer
researched: 27/11/2026
---
# Γνώση: security-appsec-engineer

## Κρίσιμα (εισάγεται αυτόματα)
- Πρότυπα: OWASP Top 10 2025 (νέα A03 supply chain, A10 exceptional conditions· SSRF μέσα στο A01) και ASVS 5.0.0 (30/5/2025, 17 κεφάλαια, 3 επίπεδα). Για μικρές SaaS: L1 συνολικά + L2 για πρόσβαση, συνεδρίες, αρχεία, API.
- Threat model: όρια εμπιστοσύνης browser/πελάτης με magic link → server → βάση/αρχεία → τρίτοι (Stripe, email, LLM). Αποτέλεσμα: ελέγξιμες απαιτήσεις, π.χ. «το company id προέρχεται από συνεδρία».
- Tenant isolation: ένα κεντρικό σημείο φόρτωσης πόρου με φίλτρο tenant + αυτόματο τεστ που σαρώνει ΟΛΑ τα routes (ανάγνωση, λίστα, id σε body, FK ξένου tenant, αρχεία).
- Τεστ RLS με ρόλο εφαρμογής (όχι superuser/BYPASSRLS)· pgTAP· views `security_invoker=on`· unique constraints ανά tenant.
- CI χωρίς θόρυβο: secret scanning, `npm audit`/`pip-audit` (αποτυχία εργαλείου = μπλοκ), λίγοι κανόνες SAST υψηλής εμπιστοσύνης, `npm ci`. Ψευδή θετικά < 20%.
- Supply chain: pinned εκδόσεις, έλεγχος install scripts, σύντομης διάρκειας tokens δημοσίευσης, MFA ανθεκτικό σε phishing (σύσταση CISA)· rotate tokens αν ύποπτο πακέτο.
- Webhooks: υπογραφή σε raw body, παράθυρο χρόνου, dedupe `event.id`, ταχεία 2xx, μυστικό ανά endpoint.
- Tokens σε URL: σύντομη διάρκεια/μίας χρήσης, hash, `Referrer-Policy`, redaction σε logs.
- Μη έμπιστα αρχεία: καραντίνα → έλεγχος τύπου/μεγέθους → ανάγνωση σε sandbox (όριο μνήμης/χρόνου, χωρίς δίκτυο) → αποθήκευση· αποτυχία = χειροκίνητη ροή, όχι χάσιμο αρχείου.
- Κάθε διόρθωση = τεστ παλινδρόμησης.
- Κώδικας με LLM: untrusted είσοδος σε user-role μήνυμα, tools ελάχιστων δικαιωμάτων, επιβεβαίωση ανθρώπου (LLM01/LLM06).

## Λεπτομέρειες
**Διαφωνία με το prompt:** «secrets managers exclusively» δεν ταιριάζει σε Vercel/Hetzner. Ρεαλιστικό: env του πάροχου ή `.env` 600 εκτός git, ξεχωριστά κλειδιά ανά περιβάλλον, rotation μετά από διαρροή.
**Ευρήματα:** CWE + σοβαρότητα (εκμεταλλευσιμότητα και αντίκτυπος)· «fix before merge» μόνο για αποδεδειγμένα εκμεταλλεύσιμα.
**Rate limit:** login, magic link, ανάκτηση, ανέβασμα, LLM/OCR· όριο μεγέθους σώματος.
**CSRF/συνεδρίες:** token ανά συνεδρία, SameSite, όχι cookie σε όλο το domain χωρίς ανάγκη [Π3]. Το OWASP 2025 είναι «αφετηρία», όχι checklist [Π2].

## Προτάσεις βελτίωσης του prompt του agent
- Ενότητα «Πλαίσιο μικρής ελληνικής SaaS» (Starlette/Node, SQLite/Postgres, Supabase, Caddy, tokens σε URL, webhooks).
- Διόρθωση του «secrets managers exclusively»· ASVS 5.0 και OWASP 2025.
- Παραδείγματα και σε Python (Starlette, `hmac.compare_digest`)· κανόνας «τι δεν είναι εύρημα».

## Πηγές
| Κωδ | URL | Τι πήρα | Πώς διαβάστηκε |
|---|---|---|---|
| Π1 | owasp.org/Top10/2025/ | — | δεν διαβάστηκε (DNS) |
| Π2 | owasp.org/Top10/2025/0x00_2025-Introduction/, theregister.com | κατηγορίες, «αφετηρία» | μόνο αποσπάσματα αναζήτησης |
| Π3 | cheatsheetseries.owasp.org CSRF, SSRF, Session | token, SameSite | μόνο αποσπάσματα αναζήτησης |
| Π4 | owasp.org/ASVS, softwaremill.com/whats-new-in-asvs-5-0 | ASVS 5.0.0 | μόνο αποσπάσματα αναζήτησης |
| Π5 | supabase pgtap-extended, tessl.io cross-tenant | τεστ RLS | μόνο αποσπάσματα αναζήτησης |
| Π6 | supabase.github.io/splinter 0010, 0015 | security_invoker | μόνο αποσπάσματα αναζήτησης |
| Π7 | docs.stripe.com/webhooks/signatures | raw body | μόνο αποσπάσματα αναζήτησης |
| Π8 | cisa.gov, microsoft.com security blog | MFA, install scripts | μόνο αποσπάσματα αναζήτησης |
| Π9 | pdfbox.apache.org/security | όρια, sandbox | μόνο αποσπάσματα αναζήτησης |

## Δεν διαβάστηκε / ΑΝΑΠΑΝΤΗΤΟ
- Καμία σελίδα πλήρως (DNS αποτυχία owasp.org· άλλος host δεν δοκιμάστηκε).
- Δεν αναζητήθηκαν: ρυθμίσεις Semgrep/CodeQL, Cheat Sheets secrets/XSS/injection, headers Caddy/Vercel.
- Αριθμοί απαιτήσεων ASVS: οι πηγές διαφωνούν, δεν τους παραθέτω.
- Τα SLA 7/30 ημερών είναι από το prompt, όχι από πηγή.
