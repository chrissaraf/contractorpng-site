#!/usr/bin/env python3
"""Έλεγχος αξιοπιστίας για ροές n8n (εξαγωγή JSON). Μόνο ανάγνωση· δεν συνδέεται πουθενά και δεν τυπώνει τιμές μυστικών.
Χρήση: python3 lint.py ροή.json [άλλη.json …]   (έξοδος = πλήθος ΚΡΙΣΙΜΩΝ ευρημάτων)"""
import json, re, sys

SECRET = re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}|sk-(?:proj|svcacct)-[A-Za-z0-9_\-]{20,}|\b[sr]k_live_[A-Za-z0-9]{16,}|\bAKIA[0-9A-Z]{16}\b|"
                    r"\bghp_[A-Za-z0-9]{30,}|\bxox[abprs]-[A-Za-z0-9\-]{10,}|\bAIza[0-9A-Za-z_\-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY|"
                    r"postgres(?:ql)?://[^\s:/@]+:[^\s@/]{6,}@(?!localhost|127\.0\.0\.1)")
DEDUPE = re.compile(r"dedup|idempot|already|υπάρχει|διπλ|seen|exists|removeDuplicates", re.I)
WRITE_HTTP = ("POST", "PUT", "PATCH", "DELETE")
LLM_HOSTS = ("api.anthropic.com", "api.openai.com", "generativelanguage.googleapis.com")


def text(o):
    return json.dumps(o, ensure_ascii=False)


def lint(flow):
    """Επιστρέφει [(σοβαρότητα, κωδικός, κόμβος, μήνυμα)]. Σοβαρότητα: ΚΡΙΣΙΜΟ ή ΠΡΟΣΟΧΗ."""
    out, nodes = [], flow.get("nodes", [])
    conns = flow.get("connections", {})
    if not (flow.get("settings") or {}).get("errorWorkflow"):
        out.append(("ΠΡΟΣΟΧΗ", "N1", "(ροή)", "δεν έχει ροή σφαλμάτων (settings.errorWorkflow): μια αποτυχία περνά αθόρυβα· όρισε ροή που ειδοποιεί"))
    all_text = text(nodes)
    has_dedupe = bool(DEDUPE.search(all_text))
    webhooks = {n["name"] for n in nodes if n["type"].endswith("webhook")}
    after_webhook = {t["node"] for src in webhooks for c in (conns.get(src, {}).get("main") or []) for t in c}
    for n in nodes:
        t, name, p = n.get("type", ""), n.get("name", "?"), n.get("parameters", {})
        raw = text(p)
        if SECRET.search(raw):
            out.append(("ΚΡΙΣΙΜΟ", "N3", name, "κλειδί ή κωδικός γραμμένος μέσα στη ροή· πέρασέ το από Credentials του n8n και άλλαξέ το, γιατί η ροή εξάγεται/αντιγράφεται"))
        if re.search(r"authorization|x-api-key", raw, re.I) and (p.get("authentication") in (None, "none")) and re.search(r"\"value\": \"(Bearer |sk-)[^{=]", raw):
            out.append(("ΚΡΙΣΙΜΟ", "N3", name, "κεφαλίδα Authorization με σταθερή τιμή αντί για Credentials"))
        if t.endswith("webhook") and p.get("authentication", "none") == "none":
            out.append(("ΚΡΙΣΙΜΟ", "N4", name, "webhook χωρίς πιστοποίηση: οποιοσδήποτε με το URL ξεκινά τη ροή· βάλε Header Auth ή υπογραφή"))
        if t.endswith("httpRequest"):
            url = str(p.get("url", ""))
            method = str(p.get("method", "GET")).upper()
            llm = any(h in url for h in LLM_HOSTS)
            if not n.get("retryOnFail"):
                out.append(("ΠΡΟΣΟΧΗ", "N2", name, "κλήση δικτύου χωρίς retryOnFail (προτείνεται 3 προσπάθειες, αναμονή 2-5 s)" + (" — κλήση LLM: 429/529 είναι συχνά" if llm else "")))
            if "timeout" not in raw.lower():
                out.append(("ΠΡΟΣΟΧΗ", "N2", name, "κλήση δικτύου χωρίς timeout (options.timeout): μια κρεμασμένη κλήση κρατά όλη τη ροή"))
            if method in WRITE_HTTP and not llm and not has_dedupe:
                out.append(("ΠΡΟΣΟΧΗ", "N7", name, f"εγγραφή ({method}) χωρίς κανένα βήμα ελέγχου διπλών στη ροή· το ίδιο email/τιμολόγιο θα ξαναγραφεί αν ξανατρέξει"))
        if t.endswith("gmail") and str(p.get("operation", "")).lower() in ("send", "reply"):
            out.append(("ΚΡΙΣΙΜΟ", "N6", name, "στέλνει email αυτόματα· κανόνας Χρήστου: μόνο πρόχειρα (draft) που εγκρίνει ο ίδιος"))
        if t.endswith("emailSend"):
            out.append(("ΚΡΙΣΙΜΟ", "N6", name, "στέλνει email αυτόματα· κανόνας Χρήστου: μόνο πρόχειρα (draft) που εγκρίνει ο ίδιος"))
        if (n.get("onError") == "continueRegularOutput" or n.get("continueOnFail")) and (
                t.endswith(("httpRequest", "postgres", "supabase", "googleSheets")) and str(p.get("method", "POST")).upper() != "GET"):
            out.append(("ΠΡΟΣΟΧΗ", "N9", name, "κόμβος εγγραφής που συνεχίζει μετά από σφάλμα: αποτυχημένη εγγραφή δεν φαίνεται πουθενά"))
        if name in after_webhook and re.search(r"\{\{\s*\$json\.(?!body|headers|params|query)\w+", raw):
            out.append(("ΠΡΟΣΟΧΗ", "N5", name, "ανάγνωση $json.<πεδίο> αμέσως μετά από webhook· τα δεδομένα του αιτήματος είναι στο $json.body"))
    llm_nodes = [n for n in nodes if any(h in text(n.get("parameters", {})) for h in LLM_HOSTS) or "langchain" in n.get("type", "")]
    writes = [n for n in nodes if str(n.get("parameters", {}).get("method", "")).upper() in WRITE_HTTP
              and not any(h in text(n.get("parameters", {})) for h in LLM_HOSTS)]
    if llm_nodes and writes and not re.search(r"σύνολο|total|φπα|vat|sum|αθροισ", all_text, re.I):
        out.append(("ΠΡΟΣΟΧΗ", "N8", "(ροή)", "ΑΙ διαβάζει ποσά και η ροή γράφει, αλλά δεν υπάρχει έλεγχος αθροίσματος (καθαρό + ΦΠΑ = σύνολο) πριν από την εγγραφή"))
    return out


def main(argv):
    crit = 0
    for path in argv:
        try:
            flow = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"{path}: δεν διαβάστηκε ({e})"); crit += 1; continue
        found = lint(flow)
        print(f"== {path}: {len(found)} ευρήματα")
        for sev, code, node, msg in found:
            print(f"  [{sev}] {code} · {node}: {msg}")
            crit += sev == "ΚΡΙΣΙΜΟ"
    return crit


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) if len(sys.argv) > 1 else print(__doc__) or 2)
