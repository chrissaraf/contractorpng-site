#!/usr/bin/env python3
"""Μηχανισμός μάθησης του κιτ agents. Δύο ρόλοι σε ένα αρχείο, χωρίς εξωτερικές βιβλιοθήκες:

1. HOOK (το καλούν τα hooks του `.claude/settings.json`):
   - SessionStart / SubagentStart: δίνει στον συντονιστή και σε ΚΑΘΕ agent, αυτόματα και πριν ξεκινήσει, τα μαθήματα
     που τον αφορούν (κοινά του κιτ, του agent, της εφαρμογής) και τα «Κρίσιμα» του πακέτου γνώσης του. Έτσι η ανάγνωση
     δεν εξαρτάται από το αν ο agent θυμήθηκε να ανοίξει αρχείο.
   - UserPromptSubmit: αν το μήνυμα του χρήστη μοιάζει με διόρθωση ή παράπονο («λάθος», «σου το έχω ξαναπεί»...),
     θυμίζει στον συντονιστή να λύσει τη ρίζα, να ελέγξει όλη την εφαρμογή και να γράψει μάθημα.
2. ΕΡΓΑΛΕΙΟ ΓΡΑΜΜΗΣ ΕΝΤΟΛΩΝ για τον συντονιστή:
   python3 .claude/hooks/agent-kit-learn.py add --agent <όνομα[,όνομα]|all> --rule "…" --check "…" --source user|elegktis|test|ci [--scope app|kit]
   python3 .claude/hooks/agent-kit-learn.py list [--agent <όνομα>]
   python3 .claude/hooks/agent-kit-learn.py check        (έλεγχος αρχείων μαθημάτων)
   python3 .claude/hooks/agent-kit-learn.py repeat <id> [--task <id>]   (το ίδιο λάθος ξαναέγινε: μετρητής επαναλήψεων)
   python3 .claude/hooks/agent-kit-learn.py synopsi      (εβδομαδιαίος συγκεντρωτής: υποψήφια προώθησης, διορθώσεις, παλιά)
   python3 .claude/hooks/agent-kit-learn.py proothisi <id> --target hook|claude-md|skill|prompt   (καταγραφή ΜΕΤΑ από ναι του Χρήστη)
   Λογοδοσία (docs/agent-kit/logodosia.md):
   python3 .claude/hooks/agent-kit-learn.py epidoseis event --kind <είδος> --agent <όνομα> [--task <id>] [--role owner|checker] [--class S|M|L] [--budget under|over] [--checked yes|no]
   python3 .claude/hooks/agent-kit-learn.py epidoseis table | release [--today ΕΕΕΕ-ΜΜ-ΗΗ]
   python3 .claude/hooks/agent-kit-learn.py vivlio add --what "…" --cause "…" --owner <agent> [--checker <agent>] [--task <id>] [--hidden]
   python3 .claude/hooks/agent-kit-learn.py vivlio close <E-ηηη> --agent <agent|all> --rule "…" --check "…" --test "…"

Αν κάτι πάει στραβά, το hook δεν μπλοκάρει ποτέ: αφήνει τη δουλειά να συνεχίσει.
Μόνο γνώση για τον τρόπο δουλειάς: το εργαλείο αρνείται ποσά, email, κλειδιά και μεγάλους αριθμούς."""
import argparse, datetime, hashlib, json, os, re, sys, unicodedata

KIT_DIR = "docs/agent-kit"
SHARED = f"{KIT_DIR}/lessons.md"                  # μαθήματα της εφαρμογής για όλους (συντονιστής)
PER_AGENT = f"{KIT_DIR}/lessons"                   # μαθήματα της εφαρμογής ανά agent
KIT_LESSONS = f"{KIT_DIR}/kit-lessons"             # μαθήματα του κιτ (ενημερώνονται με το κιτ)
KNOWLEDGE = f"{KIT_DIR}/knowledge"                 # πακέτα γνώσης (έρευνα) ανά agent
CANDIDATES = f"{KIT_DIR}/kit-candidates.md"        # μαθήματα της εφαρμογής που αξίζουν σε όλες τις εφαρμογές
CAPS = {"koina": 1500, "kit_agent": 1500, "app_shared": 1100, "app_agent": 1300, "knowledge": 2600, "pedio": 1500}
TOTAL_CAP = 9400
CRIT_HEAD = "## Κρίσιμα"
ENTRY = re.compile(r"^- \[(\d\d/\d\d/\d{4}) · ([^\]]+)\] (.+?)(?: — έλεγχος: (.+?))? \(id:([0-9a-f]{8})\)\s*$")
FORBIDDEN = [
    (re.compile(r"\d[\d.]*,\d{2}\s?€|€\s?\d"), "ποσό σε ευρώ"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "διεύθυνση email"),
    (re.compile(r"\d{7,}"), "μεγάλος αριθμός (ΑΦΜ/τηλέφωνο/κωδικός)"),
    (re.compile(r"(sk-[A-Za-z0-9]{8,}|eyJ[A-Za-z0-9_-]{10,}|ghp_[A-Za-z0-9]{10,}|AKIA[A-Z0-9]{8,}|password\s*[:=])", re.I), "κλειδί ή κωδικός"),
]
REPEATS = "docs/control/epanalipseis.jsonl"       # ξαναέγινε ένα μάθημα (id) ή προωθήθηκε (μόνο id, ημερομηνία, στόχος)
CORRECTIONS = "docs/control/diorthoseis.jsonl"    # πότε διόρθωσε ο Χρήστης (μόνο ημερομηνία, ΠΟΤΕ το κείμενό του)
PROMOTE_AT, WINDOW_DAYS, STALE_DAYS = 2, 30, 90   # ×2 σε 30 ημέρες → πρόταση προώθησης· 90 ημέρες χωρίς επανεμφάνιση → παλιό
LESSON_LINE = re.compile(r"^- \[(\d\d/\d\d/\d{4}) · [^\]]+\] (.*?)\(id:([0-9a-f]{8})\)\s*$")
VIVLIO = f"{KIT_DIR}/vivlio-lathon.md"            # βιβλίο λαθών της εφαρμογής (γενικευμένο, χωρίς δεδομένα)
LEDGER = "docs/control/epidoseis.jsonl"           # γεγονότα επιδόσεων ανά agent (χωρίς δεδομένα εταιρείας)
KINDS = {"task": "εργασία (υπεύθυνος ή ελεγκτής)", "caught": "λάθος που πιάστηκε πριν φτάσει στον Χρήστη",
         "reached_user": "λάθος που βρήκε ο Χρήστης", "fix_round": "γύρος διόρθωσης",
         "false_ready": "ψευδές «έτοιμο»", "hidden_error": "κρυμμένο λάθος που ο συγγραφέας ήξερε",
         "checker_wrong": "ΟΚ ελεγκτή σε λάθος", "clean7": "μπόνους: 7 ημέρες χωρίς λάθος"}
HEAVY = ("false_ready", "hidden_error")
CORRECTION = [
    r"λαθο[ςσ]", r"δεν ειναι σωστ", r"δεν δουλευ", r"δεν στεκ", r"σου (το )?(εχω )?(ξανα)?(πει|ειπα)", r"ξαναπει", r"ξανα το ιδιο", r"παλι το ιδιο",
    r"κυνηγ", r"κατι δεν παει", r"χαλια", r"μην ξανα", r"να μην ξανα", r"ξανα και ξανα", r"εκνευριζ", r"δεν το ηθελα", r"οχι αυτο"]


def out(obj):
    print(json.dumps(obj))
    sys.exit(0)


def project_dir(data=None):
    return os.environ.get("CLAUDE_PROJECT_DIR") or (data or {}).get("cwd") or os.getcwd()


def read(root, rel):
    try:
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").replace("ς", "σ")


def entries(text):
    """Οι γραμμές-μαθήματα (νεότερη πρώτη). Δέχεται και τις παλιές γραμμές πίνακα/κουκκίδας του lessons.md."""
    res = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("- ") or (s.startswith("|") and not s.startswith("|---") and "Ημερομηνία" not in s):
            res.append(s)
    return res


def clip(items, cap):
    out_, used = [], 0
    for it in items:
        if used + len(it) + 1 > cap:
            break
        out_.append(it); used += len(it) + 1
    return "\n".join(out_)


def critical(text):
    """Η ενότητα «## Κρίσιμα» ενός πακέτου γνώσης (έως την επόμενη ενότητα)."""
    m = re.search(rf"^{re.escape(CRIT_HEAD)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def pedio_of(text):
    """Τα πεδία γνώσης του agent: `pedio: a` ή `pedio: a, b`."""
    m = re.search(r"^pedio:[ \t]*(.+)$", text, re.M)
    return re.findall(r"[A-Za-z0-9_-]+", m.group(1)) if m else []


def kit_agents(root):
    try:
        return {a["name"] for a in json.loads(read(root, f"{KIT_DIR}/catalog.json"))}
    except Exception:
        return set()


def build_context(root, agent):
    """Το κείμενο που εισάγεται στον agent (ή στον συντονιστή αν agent=None)."""
    parts = []
    koina = clip(entries(read(root, f"{KIT_LESSONS}/koina.md")), CAPS["koina"])
    if koina:
        parts.append("Κοινά μαθήματα του κιτ (εφαρμόζονται σε κάθε δουλειά):\n" + koina)
    if agent:
        mine = clip(entries(read(root, f"{KIT_LESSONS}/{agent}.md")), CAPS["kit_agent"])
        if mine:
            parts.append(f"Μαθήματα του κιτ για τον ρόλο σου ({agent}):\n" + mine)
    app_shared = clip(entries(read(root, SHARED)), CAPS["app_shared"])
    if app_shared:
        parts.append("Μαθήματα αυτής της εφαρμογής:\n" + app_shared)
    if agent:
        app_mine = clip(entries(read(root, f"{PER_AGENT}/{agent}.md")), CAPS["app_agent"])
        if app_mine:
            parts.append(f"Μαθήματα αυτής της εφαρμογής για τον ρόλο σου ({agent}):\n" + app_mine)
        kn = read(root, f"{KNOWLEDGE}/{agent}.md")
        crit = critical(kn)
        if crit:
            parts.append(f"Πακέτο γνώσης σου (από έρευνα σε αποσπάσματα αναζήτησης, όχι επίσημη επαλήθευση· νόμοι και αριθμοί επαληθεύονται πριν μπουν στην εφαρμογή· ολόκληρο στο {KNOWLEDGE}/{agent}.md):\n" + crit[:CAPS["knowledge"]])
        for ped in pedio_of(kn):
            pc = critical(read(root, f"{KNOWLEDGE}/_pedio/{ped}.md"))
            if pc:
                parts.append(f"Γνώση πεδίου ({ped}):\n" + pc[:CAPS["pedio"]])
    if not parts:
        return ""
    head = ("ΜΑΘΗΜΑΤΑ ΚΙΤ (υποχρεωτικά· μην επαναλάβεις λάθος που αναφέρεται εδώ). "
            + ("Αν στη δουλειά σου βρεις ΝΕΟ είδος λάθους ή ο χρήστης σε διορθώσει, γράψ' το στην αναφορά σου στο πεδίο «Μάθημα» "
               "(μία γραμμή: κανόνας · πώς ελέγχεται)." if agent else
               "Μετά από κάθε διόρθωση του χρήστη ή εύρημα ελέγχου νέου είδους, κατέγραψε μάθημα: "
               "python3 .claude/hooks/agent-kit-learn.py add …"))
    text = head + "\n\n" + "\n\n".join(parts)
    return text[:TOTAL_CAP]


def hook(data):
    event = data.get("hook_event_name", "")
    root = project_dir(data)
    if event == "SessionStart":
        ctx = build_context(root, None)
    elif event == "SubagentStart":
        agent = data.get("agent_type", "")
        ctx = build_context(root, agent if agent in kit_agents(root) else None) if agent else ""
        if agent and agent not in kit_agents(root):
            ctx = ""  # ξένοι agents (Explore, general-purpose): δεν τους φορτώνουμε
    elif event == "UserPromptSubmit":
        p = fold(data.get("prompt", "") or "")
        if len(p) <= 600 and any(re.search(x, p) for x in CORRECTION):  # μεγάλα μηνύματα (αναθέσεις, επικολλημένα σφάλματα) δεν είναι διορθώσεις
            _log_correction(root)
            ctx = ("Ο χρήστης φαίνεται να διορθώνει ή να παραπονιέται. Μετά τη διόρθωση: (1) ονόμασε τη ΛΟΓΙΚΗ του λάθους και έλεγξε ΟΛΗ "
                   "την εφαρμογή για το ίδιο· (2) κατέγραψε μάθημα με `python3 .claude/hooks/agent-kit-learn.py add --agent <agent|all> "
                   "--rule \"…\" --check \"πώς ελέγχεται\" --source user` (προσθέτεις `--scope kit` αν ισχύει σε κάθε εφαρμογή)· "
                   "(3) στην αναφορά πες σε μία γραμμή ποιο μάθημα γράφτηκε.")
        else:
            ctx = ""
    else:
        return
    if ctx:
        out({"hookSpecificOutput": {"hookEventName": event, "additionalContext": ctx}})


def _log_correction(root):
    """Μέτρηση διόρθωσης του Χρήστη: μόνο ώρα, ποτέ το κείμενό του. Αν αποτύχει, δεν μπλοκάρει τίποτα."""
    try:
        _append_jsonl(root, CORRECTIONS, {"kind": "diorthosi"})
    except Exception:
        pass


def _append_jsonl(root, rel, ev):
    ev = {"at": _now(), **ev}
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")


def _read_jsonl(root, rel):
    rows = []
    for line in read(root, rel).splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    return rows


def _today():
    """Σημερινή ημερομηνία στην ίδια βάση (UTC) με τα γεγονότα `at`."""
    return datetime.datetime.now(datetime.timezone.utc).date()


def _date(s):
    return datetime.datetime.strptime(s, "%d/%m/%Y").date()


def _at_date(ev):
    try:
        return datetime.datetime.strptime(ev["at"][:10], "%Y-%m-%d").date()
    except Exception:
        return None


def all_lessons(root):
    """id → {date, rule, file, app}. app=True για μαθήματα της εφαρμογής (όχι του κιτ)."""
    res = {}
    files = [SHARED, CANDIDATES]
    for sub in (PER_AGENT, KIT_LESSONS):
        d = os.path.join(root, sub)
        if os.path.isdir(d):
            files += [f"{sub}/{f}" for f in sorted(os.listdir(d)) if f.endswith(".md")]
    for rel in files:
        for line in read(root, rel).splitlines():
            m = LESSON_LINE.match(line.strip())
            if m and m.group(3) not in res:
                try:
                    res[m.group(3)] = {"date": _date(m.group(1)), "rule": m.group(2), "file": rel,
                                       "app": not rel.startswith(KIT_LESSONS)}
                except ValueError:
                    pass
    return res


def occurrences(root, rid, lessons, rows=None):
    """Ημερομηνίες εμφάνισης: η πρώτη (του μαθήματος) και κάθε «ξαναέγινε»."""
    rows = _read_jsonl(root, REPEATS) if rows is None else rows
    days = [lessons[rid]["date"]] if rid in lessons else []
    days += [d for d in (_at_date(r) for r in rows if r.get("id") == rid and "promoted" not in r) if d]
    return sorted(days)


def window_count(days, today):
    """Πόσες εμφανίσεις χωράνε σε παράθυρο 30 ημερών που τελειώνει μέσα στις τελευταίες 30 ημέρες (παλιά ζευγάρια δεν μετρούν)."""
    days = [d for d in days if d <= today]
    best = 0
    for end in days:
        if (today - end).days <= WINDOW_DAYS:
            best = max(best, sum(1 for x in days if 0 <= (end - x).days <= WINDOW_DAYS))
    return best


def promoted_ids(root):
    return {r["id"] for r in _read_jsonl(root, REPEATS) if r.get("promoted")}


def _words(t):
    return {w for w in re.findall(r"\w+", fold(t)) if len(w) > 3}


def similar_to(rule, lessons):
    """Το πιο όμοιο υπάρχον μάθημα (Jaccard ≥ 0,55), ώστε να μη χαθεί η επανάληψη επειδή το διατύπωσε αλλιώς ο agent."""
    a, best = _words(rule), (0.0, None)
    for rid, l in lessons.items():
        b = _words(l["rule"])
        if len(a) >= 4 and len(b) >= 4:
            j = len(a & b) / len(a | b)
            if j > best[0]:
                best = (j, rid)
    return best[1] if best[0] >= 0.55 else None


def repeat_report(root, rid, lessons):
    days = occurrences(root, rid, lessons)
    today = _today()
    k = window_count(days, today)
    msg = f"Ξαναέγινε ×{len(days)} συνολικά, {k} σε {WINDOW_DAYS} ημέρες (τελευταία φορά {days[-1].strftime('%d/%m/%Y')}, id:{rid})."
    if k >= PROMOTE_AT and rid not in promoted_ids(root):
        msg += (f"\nΠΡΟΤΑΣΗ ΠΡΟΩΘΗΣΗΣ: το ίδιο λάθος {k} φορές σε {WINDOW_DAYS} ημέρες. Ετοίμασε ΑΚΡΙΒΕΣ diff "
                "(φρουρός με κώδικα, CLAUDE.md, skill ή prompt) και ζήτα ναι από τον Χρήστη με κάρτα απόφασης. "
                "Χωρίς ναι δεν αλλάζει κανόνας, skill ή hook.")
    return msg


def cmd_repeat(a):
    root = project_dir()
    lessons = all_lessons(root)
    if a.id not in lessons:
        sys.exit(f"Δεν υπάρχει μάθημα με id:{a.id}. Δες τα id με `list` ή στα αρχεία μαθημάτων.")
    task = (a.task or "").strip()
    if len(task) > 60 or violation(task):
        sys.exit("Το --task δέχεται έως 60 χαρακτήρες, χωρίς ποσά, email ή κλειδιά (π.χ. T-12).")
    _append_jsonl(root, REPEATS, {"id": a.id, "task": task})
    print(repeat_report(root, a.id, lessons))


def cmd_proothisi(a):
    root = project_dir()
    if a.id not in all_lessons(root):
        sys.exit(f"Δεν υπάρχει μάθημα με id:{a.id}.")
    _append_jsonl(root, REPEATS, {"id": a.id, "promoted": a.target})
    print(f"Καταγράφηκε προώθηση του id:{a.id} σε {a.target}. Κάν' το ΜΟΝΟ αφού ο Χρήστης έχει πει ναι στο ακριβές diff.")


def cmd_synopsi(a):
    """Εβδομαδιαίος συγκεντρωτής: τι ξαναέγινε, τι αξίζει προώθηση, πόσες διορθώσεις, ποια μαθήματα παλιώνουν. Μόνο διαβάζει."""
    root = project_dir()
    lessons, rows, today = all_lessons(root), _read_jsonl(root, REPEATS), _today()
    done = promoted_ids(root)
    cand, stale = [], 0
    for rid, l in lessons.items():
        days = occurrences(root, rid, lessons, rows)
        if rid not in done and window_count(days, today) >= PROMOTE_AT:
            cand.append((len(days), rid, l))
        if l["app"] and days and (today - days[-1]).days > STALE_DAYS:
            stale += 1
    print("# Συγκεντρωτής μαθημάτων (μόνο ανάγνωση)")
    print(f"\n## Υποψήφια προώθησης (×{PROMOTE_AT}+ σε {WINDOW_DAYS} ημέρες): {len(cand)}")
    for n, rid, l in sorted(cand, key=lambda x: -x[0])[:5]:
        print(f"- ×{n} συνολικά, {window_count(occurrences(root, rid, lessons, rows), today)} σε {WINDOW_DAYS} ημέρες · id:{rid} · {l['rule'][:160]}")
    if cand:
        print("Για κάθε ένα: ακριβές diff προς τον Χρήστη με κάρτα απόφασης· μετά `proothisi <id> --target …`.")
    weeks = {}
    for r in _read_jsonl(root, CORRECTIONS):
        d = _at_date(r)
        if d and (today - d).days < 28:
            weeks[(today - d).days // 7] = weeks.get((today - d).days // 7, 0) + 1
    print("\n## Διορθώσεις του Χρήστη (ενδεικτικά, από regex): " + " · ".join(
        f"{('αυτή' if w == 0 else f'−{w} εβδ.')}: {weeks.get(w, 0)}" for w in range(4)))
    print(f"\n## Παλιώνουν: {stale} μαθήματα της εφαρμογής χωρίς επανεμφάνιση πάνω από {STALE_DAYS} ημέρες (προς αρχειοθέτηση με ναι, όχι σβήσιμο)")


def violation(text):
    text = re.sub(r"\(id:[0-9a-f]{8}\)", "", text)
    for rx, why in FORBIDDEN:
        if rx.search(text):
            return why
    return None


def norm_id(rule):
    return hashlib.sha1(re.sub(r"\W+", "", fold(rule)).encode("utf-8")).hexdigest()[:8]


def add_line(path, line, rid):
    """Βάζει τη γραμμή πρώτη (νεότερη πρώτη). Επιστρέφει False αν υπάρχει ήδη το ίδιο μάθημα."""
    text = ""
    if os.path.exists(path):
        text = open(path, encoding="utf-8").read()
        if f"(id:{rid})" in text:
            return False
    if not text:
        text = "# Μαθήματα\n\n"
    lines = text.split("\n")
    at = next((i for i, l in enumerate(lines) if l.startswith("- ") or l.startswith("| ")), None)
    if at is None:
        lines = text.rstrip("\n").split("\n") + ["", line, ""]
    else:
        lines.insert(at, line)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return True


def cmd_add(a):
    root = project_dir()
    rule, check = a.rule.strip(), (a.check or "").strip()
    if not rule or len(rule) > 400 or len(check) > 300:
        sys.exit("Ο κανόνας είναι υποχρεωτικός (έως 400 χαρακτήρες) και ο έλεγχος έως 300.")
    for t in (rule, check):
        why = violation(t)
        if why:
            sys.exit(f"Το μάθημα δεν γράφεται: περιέχει {why}. Μόνο γνώση για τον τρόπο δουλειάς, ποτέ δεδομένα.")
    agents = [x.strip() for x in a.agent.split(",") if x.strip()]
    known = kit_agents(root)
    for x in agents:
        if x != "all" and known and x not in known:
            sys.exit(f"Άγνωστος agent «{x}». Δώσε όνομα από το {KIT_DIR}/catalog.json ή «all».")
    date = datetime.date.today().strftime("%d/%m/%Y")
    rid = norm_id(rule)
    lessons = all_lessons(root)
    existed = rid in lessons
    near = None if existed or getattr(a, "new", False) else similar_to(rule, lessons)
    if near:
        sys.exit(f"Δεν γράφτηκε: μοιάζει με υπάρχον μάθημα id:{near} («{lessons[near]['rule'][:120]}»). "
                 f"Αν είναι το ίδιο λάθος: `agent-kit-learn.py repeat {near}`. Αν είναι διαφορετικό: ξανατρέξε με --new.")
    body = f"{rule}" + (f" — έλεγχος: {check}" if check else "")
    line = f"- [{date} · {a.source}] {body} (id:{rid})"
    written, existed_in_target = [], False
    for x in agents:
        path = os.path.join(root, SHARED if x == "all" else f"{PER_AGENT}/{x}.md")
        if add_line(path, line, rid):
            written.append(os.path.relpath(path, root))
        else:
            existed_in_target = True
    if a.scope == "kit":
        cline = f"- [{date} · {a.source}] agent={','.join(agents)} · {body} (id:{rid})"
        cpath = os.path.join(root, CANDIDATES)
        if add_line(cpath, cline, rid):
            written.append(CANDIDATES)
    print("Γράφτηκε: " + ", ".join(written) if written else "Υπάρχει ήδη (ίδιο μάθημα): δεν γράφτηκε νέα γραμμή.")
    if existed_in_target:
        days = occurrences(root, rid, lessons)
        if days and days[-1] >= _today():
            print("Ήδη καταγεγραμμένο σήμερα: δεν μετρήθηκε ως επανάληψη. Αν ο Χρήστης το ξαναείπε, `repeat <id>`.")
        else:
            _append_jsonl(root, REPEATS, {"id": rid})
            print(repeat_report(root, rid, lessons))


def cmd_list(a):
    root = project_dir()
    if a.agent:
        print(clip(entries(read(root, f"{PER_AGENT}/{a.agent}.md")), 5000) or "—")
    else:
        print(clip(entries(read(root, SHARED)), 5000) or "—")


def cmd_check(a):
    root = project_dir()
    problems = []
    files = [SHARED, CANDIDATES]
    for sub in (PER_AGENT, KIT_LESSONS):
        d = os.path.join(root, sub)
        if os.path.isdir(d):
            files += [f"{sub}/{f}" for f in sorted(os.listdir(d)) if f.endswith(".md")]
    for rel in files:
        for i, line in enumerate(read(root, rel).splitlines(), 1):
            if line.startswith("- "):
                why = violation(line)
                if why:
                    problems.append(f"{rel}:{i}: περιέχει {why}")
                if rel != SHARED and not ENTRY.match(line) and "agent=" not in line:
                    problems.append(f"{rel}:{i}: η γραμμή δεν έχει τη μορφή «- [ηη/μμ/εεεε · πηγή] κανόνας (id:…)»")
    print("\n".join(problems) if problems else "ΟΚ")
    sys.exit(1 if problems else 0)


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _events(root):
    rows = []
    for line in read(root, LEDGER).splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    return rows


def _append_event(root, ev):
    ev = {"at": _now(), **ev}
    p = os.path.join(root, LEDGER)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")


def _check_agent(root, name):
    known = kit_agents(root)
    if name != "syntonistis" and known and name not in known:
        sys.exit(f"Άγνωστος agent «{name}». Δώσε όνομα από το {KIT_DIR}/catalog.json ή «syntonistis».")


def cmd_ev(a):
    root = project_dir()
    if a.kind not in KINDS:
        sys.exit("Άγνωστο είδος. Διάλεξε ένα από: " + ", ".join(KINDS))
    _check_agent(root, a.agent)
    ev = {"kind": a.kind, "agent": a.agent, "task": a.task or "", "role": a.role}
    if a.kind == "task":
        if not (a.klass and a.budget and a.checked):
            sys.exit("Η εγγραφή «task» θέλει --class S|M|L --budget under|over --checked yes|no.")
        ev.update({"class": a.klass, "budget": a.budget, "checked": a.checked})
    _append_event(root, ev)
    print("Γράφτηκε: " + a.kind + " · " + a.agent)


def score_table(rows):
    """Επιστρέφει {agent: μετρητές}. Κάθε agent έχει ρόλο υπεύθυνου και ελεγκτή στις εργασίες του."""
    t = {}
    for r in rows:
        a = t.setdefault(r.get("agent", "?"), {k: 0 for k in KINDS})
        k = r.get("kind")
        if k in a:
            a[k] += 1
    return t


def verdict(c):
    """Κανόνας κλιμάκωσης: βαρύ γεγονός ή ≥2 λάθη στον Χρήστη σε 10 εργασίες (με ελάχιστο δείγμα 5) = κακό ρεκόρ."""
    heavy = sum(c[k] for k in HEAVY)
    if heavy:
        return "ΚΑΚΟ ΡΕΚΟΡ (βαρύ γεγονός)"
    if c["task"] >= 5 and c["reached_user"] + c["checker_wrong"] >= 2 and (c["reached_user"] + c["checker_wrong"]) * 10 >= 2 * c["task"]:
        return "ΚΑΚΟ ΡΕΚΟΡ (λάθη στον Χρήστη)"
    if c["task"] < 5:
        return "μικρό δείγμα"
    return "ΟΚ"


def net_score(c):
    return c["clean7"] - 3 * (c["reached_user"] + c["checker_wrong"]) - 9 * sum(c[k] for k in HEAVY)


def cmd_table(a):
    root = project_dir()
    t = score_table(_events(root))
    if not t:
        print("Καμία εγγραφή ακόμα."); return
    print("| Agent | Εργασίες | Έφτασαν στον Χρήστη | Πιάστηκαν νωρίς | Γύροι/εργασία | Ψευδές έτοιμο+κρυμμένα | ΟΚ σε λάθος | Μπόνους | Σκορ | Κρίση |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, c in sorted(t.items()):
        rounds = f"{c['fix_round'] / c['task']:.1f}" if c["task"] else "—"
        print(f"| {name} | {c['task']} | {c['reached_user']} | {c['caught']} | {rounds} | {sum(c[k] for k in HEAVY)} | "
              f"{c['checker_wrong']} | {c['clean7']} | {net_score(c)} | {verdict(c)} |")
    bad = [n for n, c in t.items() if verdict(c).startswith("ΚΑΚΟ")]
    if bad:
        print("\nΚλιμάκωση για: " + ", ".join(sorted(bad)) + " → αυστηρότερη λίστα ελέγχου (μάθημα με --check), "
              "ισχυρότερο μοντέλο για τον ρόλο στο είδος εργασίας, ή ειδικός ελεγκτής. Επιστροφή μετά από 10 εργασίες χωρίς λάθος.")


def cmd_release(a):
    """Μπόνους μόνο όταν: η εργασία πέρασε έλεγχο, ήταν κάτω από τον προϋπολογισμό και πέρασαν 7 ημέρες χωρίς λάθος."""
    root = project_dir()
    rows = _events(root)
    today = datetime.date.fromisoformat(a.today) if a.today else datetime.datetime.now(datetime.timezone.utc).date()
    bad_tasks = {r["task"] for r in rows if r.get("task") and r.get("kind") in ("reached_user", "false_ready", "hidden_error", "checker_wrong")}
    done = {(r.get("task"), r.get("agent")) for r in rows if r.get("kind") == "clean7"}
    n = 0
    for r in rows:
        if r.get("kind") != "task" or not r.get("task") or r["task"] in bad_tasks:
            continue
        if r.get("budget") != "under" or r.get("checked") != "yes" or (r["task"], r["agent"]) in done:
            continue
        if (today - datetime.date.fromisoformat(r["at"][:10])).days < 7:
            continue
        _append_event(root, {"kind": "clean7", "agent": r["agent"], "task": r["task"], "role": r.get("role", "")})
        done.add((r["task"], r["agent"])); n += 1
    print(f"Μπόνους που ελευθερώθηκαν: {n}")


def _vivlio_next(text):
    nums = [int(m) for m in re.findall(r"\bE-(\d{3})\b", text)]
    return f"E-{(max(nums) if nums else 0) + 1:03d}"


def cmd_vadd(a):
    root = project_dir()
    for t in (a.what, a.cause):
        why = violation(t)
        if why:
            sys.exit(f"Η εγγραφή δεν γράφεται: περιέχει {why}. Το βιβλίο είναι γενικευμένο: χωρίς ονόματα, ποσά ή αριθμούς παραστατικών.")
    if not a.cause.strip() or len(a.what) > 300 or len(a.cause) > 400:
        sys.exit("Η αιτία είναι υποχρεωτική (πραγματική, από ανάλυση)· τι έγινε έως 300 χαρακτήρες, αιτία έως 400.")
    _check_agent(root, a.owner)
    if a.checker:
        _check_agent(root, a.checker)
    text = read(root, VIVLIO) or "# Βιβλίο λαθών\n\nΓενικευμένο: χωρίς ονόματα πελατών, ποσά ή αριθμούς παραστατικών.\nΚλείνει μόνο με μάθημα και τεστ (`vivlio close`).\n\n"
    eid = _vivlio_next(text)
    date = datetime.date.today().strftime("%d/%m/%Y")
    line = (f"- {eid} · {date} · ΑΝΟΙΧΤΟ · τι: {a.what.strip()} · αιτία: {a.cause.strip()} · υπεύθυνος: {a.owner}"
            + (f" · ελεγκτής: {a.checker}" if a.checker else "") + (f" · εργασία: {a.task}" if a.task else ""))
    lines = text.rstrip("\n").split("\n")
    at = next((i for i, l in enumerate(lines) if l.startswith("- E-")), len(lines))
    lines.insert(at, line)
    p = os.path.join(root, VIVLIO)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    _append_event(root, {"kind": "hidden_error" if a.hidden else "reached_user", "agent": a.owner, "task": a.task or "", "role": "owner"})
    if a.checker:
        _append_event(root, {"kind": "checker_wrong", "agent": a.checker, "task": a.task or "", "role": "checker"})
    print(f"Γράφτηκε {eid} (ανοιχτό). Κλείνει με: vivlio close {eid} --agent … --rule … --test …")


def cmd_vclose(a):
    root = project_dir()
    if not (a.rule.strip() and a.test.strip()):
        sys.exit("Κλείνει μόνο με κανόνα (--rule) ΚΑΙ τεστ (--test). Εγγραφή χωρίς τεστ μένει ανοιχτή.")
    text = read(root, VIVLIO)
    rx = re.compile(rf"^(- {re.escape(a.id)} · [^\n]*?) · ΑΝΟΙΧΤΟ( · [^\n]*)$", re.M)
    if not rx.search(text):
        sys.exit(f"Δεν βρέθηκε ανοιχτή εγγραφή {a.id}.")
    why = violation(a.test)
    if why:
        sys.exit(f"Το τεστ περιέχει {why}: μόνο γνώση, ποτέ δεδομένα.")
    ns = argparse.Namespace(agent=a.agent, rule=a.rule, check=a.check or a.test, source="xristos", scope=a.scope, new=True)
    cmd_add(ns)
    rid = norm_id(a.rule)
    text = rx.sub(lambda m: f"{m.group(1)} · ΚΛΕΙΣΤΟ{m.group(2)} · μάθημα: id:{rid} · τεστ: {a.test.strip()}", text, count=1)
    open(os.path.join(root, VIVLIO), "w", encoding="utf-8").write(text)
    print(f"Έκλεισε {a.id}.")


def cli(argv):
    ap = argparse.ArgumentParser(prog="agent-kit-learn.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add"); p.add_argument("--agent", required=True); p.add_argument("--rule", required=True)
    p.add_argument("--check", default=""); p.add_argument("--source", default="user", choices=["user", "xristos", "elegktis", "test", "ci", "reviewer", "reality-checker"])
    p.add_argument("--scope", default="app", choices=["app", "kit"]); p.add_argument("--new", action="store_true"); p.set_defaults(fn=cmd_add)
    p = sub.add_parser("list"); p.add_argument("--agent", default=""); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("check"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("repeat"); p.add_argument("id"); p.add_argument("--task", default=""); p.set_defaults(fn=cmd_repeat)
    p = sub.add_parser("synopsi"); p.set_defaults(fn=cmd_synopsi)
    p = sub.add_parser("proothisi"); p.add_argument("id"); p.add_argument("--target", required=True, choices=["hook", "claude-md", "skill", "prompt"]); p.set_defaults(fn=cmd_proothisi)
    ep = sub.add_parser("epidoseis").add_subparsers(dest="sub", required=True)
    p = ep.add_parser("event"); p.add_argument("--kind", required=True); p.add_argument("--agent", required=True)
    p.add_argument("--task", default=""); p.add_argument("--role", default="owner", choices=["owner", "checker"])
    p.add_argument("--class", dest="klass", choices=["S", "M", "L"]); p.add_argument("--budget", choices=["under", "over"])
    p.add_argument("--checked", choices=["yes", "no"]); p.set_defaults(fn=cmd_ev)
    p = ep.add_parser("table"); p.set_defaults(fn=cmd_table)
    p = ep.add_parser("release"); p.add_argument("--today", default=""); p.set_defaults(fn=cmd_release)
    vv = sub.add_parser("vivlio").add_subparsers(dest="sub", required=True)
    p = vv.add_parser("add"); p.add_argument("--what", required=True); p.add_argument("--cause", required=True)
    p.add_argument("--owner", required=True); p.add_argument("--checker", default=""); p.add_argument("--task", default="")
    p.add_argument("--hidden", action="store_true"); p.set_defaults(fn=cmd_vadd)
    p = vv.add_parser("close"); p.add_argument("id"); p.add_argument("--agent", required=True); p.add_argument("--rule", required=True)
    p.add_argument("--check", default=""); p.add_argument("--test", required=True)
    p.add_argument("--scope", default="app", choices=["app", "kit"]); p.set_defaults(fn=cmd_vclose)
    a = ap.parse_args(argv)
    a.fn(a)


def main():
    if len(sys.argv) > 1:
        cli(sys.argv[1:]); return
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    except Exception:
        sys.exit(0)
    try:
        hook(data)
    except SystemExit:
        raise
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
