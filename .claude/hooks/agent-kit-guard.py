#!/usr/bin/env python3
"""Φρουρός του κιτ agents (πρόσθετο `guard`). Το καλούν τα hooks του `.claude/settings.json`.

Κάνει τρία πράγματα, με κώδικα αντί για οδηγίες:
1. PreToolUse: σταματά push στο main/master (και --mirror/--all), διαγραφή ριζικών φακέλων, και ζητά
   επιβεβαίωση του χρήστη πριν από merge PR ή αλλαγή σε αρχεία μυστικών (.env, κλειδιά, client_secret).
   Σταματά και το `git add` ρητά ονομασμένου αρχείου μυστικών, για να μη φτάσει ποτέ στο GitHub.
2. SubagentStart / SubagentStop: γράφει μία γραμμή ανά agent στο `.claude/agent-kit-activity.jsonl`
   (ποιος, πότε, αν παρέδωσε αναφορά). Ο συντονιστής ενημερώνει τον χάρτη από εκεί και αποδεικνύει ποιοι agents έτρεξαν.
3. SubagentStop: αν ένας agent του κιτ τελειώσει χωρίς «Συμπέρασμα» (ή «Conclusion»), του ζητά μία φορά την αναφορά κατά το πρότυπο.
4. Λογοδοσία: αν ένας agent που γράφει (Ανάπτυξη, Τεκμηρίωση, e2e) δηλώνει μόνος του «έτοιμο/ολοκληρώθηκε», του ζητά μία φορά να
   ξαναγράψει ως «ΠΑΡΑΔΟΣΗ ΓΙΑ ΕΛΕΓΧΟ» με γεγονότα (το «έτοιμο» το λέει μόνο ο συντονιστής, μετά από ανεξάρτητο ελεγκτή), και σημειώνει
   στο ημερολόγιο «selfgrade». Καταγράφει επίσης βήματα και tokens (μόνο αριθμούς) κάθε agent, για τον προϋπολογισμό.

5. Μυστικά και παραγωγή (κιτ 1.30.0, από τη μελέτη aitmpl 4/12/2026): πριν από `git commit` σαρώνει τις προσθήκες για κλειδιά (Anthropic, Stripe live,
   AWS, GitHub, Slack, Google, ιδιωτικά κλειδιά, service_role του Supabase, σύνδεση βάσης με κωδικό) και σταματά χωρίς να τυπώνει την τιμή· σταματά
   εντολές προς ζωντανή βάση Supabase (host βάσης, `supabase db push/functions deploy/secrets set`…)· ζητά ναι για force push, `vercel --prod`,
   `prisma migrate deploy/reset`, `prisma db push` και για εγγραφές μέσω των εργαλείων MCP Supabase/Stripe (η ανάγνωση περνά).

6. Κανόνες του Χρήστη (κιτ 1.31.0): σταματά εγγραφή (POST/PUT/PATCH/DELETE με curl κ.ά.) σε ζωντανές εφαρμογές εκτός από τις προτάσεις του back office·
   σταματά κείμενο που αναφέρει το Contractor PNG μέσα σε προϊόν προς πώληση (τείχος)· ζητά ναι πριν μπουν στο git αρχεία Excel/CSV/επαφών/σχεδίων.

Αν κάτι πάει στραβά (χαλασμένη είσοδος, λείπει αρχείο), δεν μπλοκάρει ποτέ: αφήνει τη δουλειά να συνεχίσει.
Καμία καταγραφή περιεχομένου: μόνο όνομα agent, ώρα, γεγονός."""
import datetime, json, os, re, shlex, subprocess, sys, unicodedata

LEDGER = ".claude/agent-kit-activity.jsonl"
PROTECTED = {"main", "master"}
REPORT_MARKS = ("Συμπέρασμα", "Conclusion")  # το πρότυπο είναι ελληνικό· δεχόμαστε και αγγλική αναφορά


def out(obj):
    print(json.dumps(obj))  # ASCII: δουλεύει και σε κονσόλα χωρίς UTF-8
    sys.exit(0)


def pre(decision, reason):
    out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                "permissionDecisionReason": reason}})


def project_dir(data):
    return os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()


def work_dir(data):
    """Ο φάκελος όπου τρέχει η εντολή (για τον τρέχοντα κλάδο): πρώτα το cwd της κλήσης."""
    return data.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()


def strip_prefix(w):
    """Βγάζει «FOO=1», «sudo», «env», «command» από την αρχή μιας εντολής."""
    while w and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w[0]) or w[0] in ("sudo", "env", "command", "nohup", "time")):
        w = w[1:]
    return w


def current_branch(cwd):
    try:
        r = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=cwd, capture_output=True,
                           text=True, timeout=5)
        return r.stdout.strip()
    except Exception:
        return ""


SHELLS = ("sh", "bash", "zsh", "dash", "ksh")
SCRIPTERS = ("python", "python3", "node", "perl", "ruby")


def split_commands(command, depth=0):
    """Χωρίζει «a && b; c | d» σε απλές εντολές (λίστες λέξεων).
    Ανοίγει και τα περιτυλίγματα `sh -c "…"`, `python3 -c "…"`, `node -e "…"` (έως 3 επίπεδα), ώστε τα deny/ask να τα πιάνουν."""
    parts = re.split(r"&&|\|\||;|\||\n", command)
    words = []
    for p in parts:
        try:
            w = shlex.split(p)
        except ValueError:
            w = p.split()
        if not w:
            continue
        words.append(w)
        if depth >= 3:
            continue
        w2 = strip_prefix(w)
        if len(w2) < 3:
            continue
        prog = os.path.basename(w2[0])
        flags = [i for i, a in enumerate(w2[1:-1], 1) if re.fullmatch(r"-[a-zA-Z]*[ce]", a)]
        if not flags:
            continue
        inner = w2[flags[0] + 1]
        if prog in SHELLS:
            words.extend(split_commands(inner, depth + 1))
        elif prog in SCRIPTERS:
            for m in re.finditer(r"\bgit\s+(?:-\S+\s+)*(?:push|commit|add)\b[^'\"\n;]*", inner):
                words.extend(split_commands(m.group(0), depth + 1))
    if depth == 0 and re.search(r"\b(?:python3?|node|perl|ruby)\b[^\n]*\s-[a-zA-Z]*[ce]\b", command):
        for m in re.finditer(r"\bgit\s+(?:-\S+\s+)*(?:push|commit|add)\b[^'\"\n;)]*", command):
            words.extend(split_commands(m.group(0), 3))
    return words


def push_target_problem(w, cwd):
    """Επιστρέφει λόγο αν το `git push` γράφει στο main/master, αλλιώς None."""
    w = strip_prefix(w)
    if len(w) < 2 or os.path.basename(w[0]) != "git":
        return None
    args = list(w[1:])
    # γενικές επιλογές του git πριν από την εντολή: -C <dir>, -c <k=v>, --no-pager κ.λπ.
    while args and args[0].startswith("-"):
        if args[0] in ("-C", "-c") and len(args) > 1:
            if args[0] == "-C":
                cwd = os.path.join(cwd, args[1])
            args = args[2:]
        else:
            args = args[1:]
    if not args or args[0] != "push":
        return None
    rest = args[1:]
    if any(a in ("--mirror", "--all") for a in rest):
        return "push με --mirror/--all γράφει και στο main"
    positional = [a for a in rest if not a.startswith("-")]
    refspecs = positional[1:]  # το πρώτο είναι το remote
    for ref in refspecs:
        dst = ref.split(":")[-1].lstrip("+")
        dst = dst.replace("refs/heads/", "")
        if dst == "HEAD":
            dst = current_branch(cwd)
        if dst in PROTECTED:
            return f"push στο {dst}"
    if not refspecs and current_branch(cwd) in PROTECTED:
        return f"push από τον κλάδο {current_branch(cwd)}"
    return None


SECRET_EXAMPLES = (".example", ".sample", ".template")
SECRET_NAMES = {"credentials.json", "id_rsa", "id_ed25519", "id_ecdsa", ".npmrc", ".pypirc", ".netrc"}
SECRET_EXT = (".pem", ".key", ".p12", ".pfx", ".keystore", ".jks")


def is_secret_file(path):
    """Αρχεία που κρατούν μυστικά: .env*, ιδιωτικά κλειδιά, client_secret*/service-account* json."""
    base = os.path.basename(path.rstrip("/")).lower()
    if not base or base.endswith(SECRET_EXAMPLES) or base.endswith(".pub"):
        return False
    if base == ".env" or base.startswith(".env."):
        return True
    if base in SECRET_NAMES or base.endswith(SECRET_EXT):
        return True
    return base.endswith(".json") and base.startswith(("client_secret", "service-account", "service_account"))


def secret_git_add(w):
    w = strip_prefix(w)
    if len(w) < 2 or os.path.basename(w[0]) != "git":
        return None
    i = 1
    while i < len(w) and w[i].startswith("-"):
        i += 2 if w[i] in ("-C", "-c") else 1
    if i >= len(w) or w[i] != "add":
        return None
    for a in w[i + 1:]:
        if not a.startswith("-") and is_secret_file(a):
            return f"git add του αρχείου μυστικών «{os.path.basename(a)}»"
    return None


def dangerous_rm(w):
    w = strip_prefix(w)
    if not w or os.path.basename(w[0]) != "rm":
        return None
    flags = "".join(a for a in w[1:] if a.startswith("-") and not a.startswith("--"))
    if "r" not in flags.lower() and "--recursive" not in w:
        return None
    for a in w[1:]:
        if a.startswith("-"):
            continue
        clean = a.rstrip("/") or "/"
        if clean in ("/", "/*", "~", "~/*", "$HOME", "${HOME}") or clean in (".git", "./.git"):
            return f"διαγραφή του «{a}»"
    return None


# ---------- Μυστικά μέσα στο περιεχόμενο (όχι μόνο στα ονόματα αρχείων) ----------
ALLOW_MARK = "agent-kit:allow-secret"  # γραμμή με αυτό το σημάδι δεν σαρώνεται (π.χ. ψεύτικο κλειδί σε test)
SECRET_PATTERNS = (
    ("κλειδί Anthropic", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("κλειδί OpenAI", re.compile(r"sk-(?:proj|svcacct|admin)-[A-Za-z0-9_\-]{20,}")),
    ("κλειδί Stripe (live)", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{16,}")),
    ("μυστικό webhook Stripe", re.compile(r"\bwhsec_[A-Za-z0-9]{20,}")),
    ("κλειδί AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("token GitHub", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{40,}")),
    ("token Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}")),
    ("κλειδί Groq", re.compile(r"\bgsk_[A-Za-z0-9]{40,}")),
    ("token Hugging Face", re.compile(r"\bhf_[A-Za-z0-9]{34,}")),
    ("token npm", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("κλειδί SendGrid", re.compile(r"\bSG\.[A-Za-z0-9_\-]{16,}\.[A-Za-z0-9_\-]{16,}")),
    ("token DigitalOcean", re.compile(r"\bdop_v1_[a-f0-9]{64}")),
    ("token PyPI", re.compile(r"\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_\-]{20,}")),
    ("token GitLab", re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}")),
    ("κλειδί xAI", re.compile(r"\bxai-[A-Za-z0-9]{40,}")),
    ("token Supabase", re.compile(r"\bsbp_[a-f0-9]{40}\b")),
    ("κλειδί Resend", re.compile(r"\bre_[A-Za-z0-9]{8,}_[A-Za-z0-9]{20,}")),
    ("κλειδί Google", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}")),
    ("ιδιωτικό κλειδί", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY")),
    ("σύνδεση βάσης με κωδικό",
     re.compile(r"postgres(?:ql)?://[^\s:/@'\"]+:([^\s@/'\"]{6,})@(?!localhost|127\.0\.0\.1|\[::1\]|host\b|hostname\b|db\b)[^\s/'\"]+")),
)
JWT = re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.(eyJ[A-Za-z0-9_\-]{10,})\.[A-Za-z0-9_\-]{10,}")
PLACEHOLDER = re.compile(r"example|xxxx|your[_\-]|placeholder|dummy|changeme|<[^>]+>|\*{4}|\.\.\.|password|postgres:postgres", re.I)
MAX_SCAN = 2_000_000


def secret_in_line(line):
    """Όνομα είδους μυστικού αν η γραμμή κρατά πραγματικό κλειδί, αλλιώς None. Δεν επιστρέφει ποτέ την τιμή."""
    if ALLOW_MARK in line:
        return None
    for name, rx in SECRET_PATTERNS:
        for m in rx.finditer(line):
            token = m.group(1) if rx.groups else m.group(0)
            if not PLACEHOLDER.search(token) and not PLACEHOLDER.search(m.group(0)):
                return name
    for m in JWT.finditer(line):
        try:
            import base64
            payload = m.group(1) + "=" * (-len(m.group(1)) % 4)
            if json.loads(base64.urlsafe_b64decode(payload)).get("role") == "service_role":
                return "κλειδί service_role του Supabase"
        except Exception:
            continue
    return None


def scan_diff(text):
    """Βρίσκει μυστικά στις προσθήκες ενός diff. Επιστρέφει [(αρχείο, είδος)] χωρίς τιμές."""
    found, cur = [], ""
    for line in text.splitlines():
        if line.startswith("+++ "):
            cur = line[4:].strip()[2:] if line[4:6] in ("b/", "a/") else line[4:].strip()
        elif line.startswith("+") and not line.startswith("+++"):
            kind = secret_in_line(line[1:])
            if kind and not is_secret_example(cur):
                found.append((cur, kind))
    return found


def is_secret_example(path):
    base = os.path.basename(path or "").lower()
    return base.endswith(SECRET_EXAMPLES)


def git_out(args, cwd):
    try:
        r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=8, errors="ignore")
        return r.stdout[:MAX_SCAN] if r.returncode == 0 else ""
    except Exception:
        return ""


def commit_secret_problem(words, whole_chain, cwd):
    """Για `git commit`: αν οι προσθήκες κρατούν κλειδί, επιστρέφει λόγο (αρχείο και είδος, ποτέ την τιμή)."""
    w = strip_prefix(words)
    if len(w) < 2 or os.path.basename(w[0]) != "git":
        return None
    i = 1
    while i < len(w) and w[i].startswith("-"):
        i += 2 if w[i] in ("-C", "-c") else 1
    if i >= len(w) or w[i] != "commit":
        return None
    flags = [a for a in w[i + 1:] if a.startswith("-")]
    all_tracked = any(a == "--all" or (not a.startswith("--") and "a" in a[1:]) for a in flags)
    # `git add … && git commit` στην ίδια εντολή: το add δεν έχει γίνει ακόμα, σαρώνουμε και ό,τι θα προστεθεί.
    chain_adds = whole_chain and any(len(x) > 1 and os.path.basename(strip_prefix(x)[0]) == "git" and "add" in strip_prefix(x)[1:4]
                                     for x in whole_chain)
    diff = git_out(["diff", "--cached", "-U0", "--no-color"], cwd)
    if all_tracked or chain_adds:
        diff += "\n" + git_out(["diff", "HEAD", "-U0", "--no-color"], cwd)
    found = scan_diff(diff)
    if chain_adds:
        for f in git_out(["ls-files", "--others", "--exclude-standard"], cwd).splitlines()[:200]:
            try:
                p = os.path.join(cwd, f)
                if os.path.getsize(p) < 300_000:
                    for n, line in enumerate(open(p, encoding="utf-8", errors="ignore"), 1):
                        kind = secret_in_line(line)
                        if kind and not is_secret_example(f):
                            found.append((f, kind))
            except Exception:
                continue
    if not found:
        return None
    uniq = sorted(set(found))[:5]
    return "το commit περιέχει μυστικό: " + "; ".join(f"{k} στο {f}" for f, k in uniq)


# ---------- Ζωντανή βάση, deploy, force push ----------
HOSTED_DB = re.compile(r"\bdb\.[a-z0-9]{10,}\.supabase\.co\b|\b[a-z0-9\-]+\.pooler\.supabase\.com\b", re.I)
SUPABASE_WRITE = {("functions", "deploy"), ("functions", "delete"), ("secrets", "set"), ("secrets", "unset"), ("config", "push"),
                  ("projects", "create"), ("projects", "delete"), ("orgs", "create"), ("branches", "create"), ("branches", "delete"),
                  ("branches", "update"), ("migration", "repair"), ("domains", "activate"), ("domains", "delete"),
                  ("ssl-enforcement", "update"), ("network-restrictions", "update"), ("backups", "restore")}


def tool_args(w, name):
    """Οι λέξεις μετά το όνομα εργαλείου (και μέσα από npx/bunx/pnpm dlx), ή None."""
    w = strip_prefix(w)
    for k, a in enumerate(w[:5]):
        if os.path.basename(a) == name:
            return w[k + 1:]
        if a not in ("npx", "bunx", "pnpx", "pnpm", "yarn", "dlx", "exec", "-y", "--yes", "-p", "--no-install") and not a.startswith("-"):
            break
    return None


def remote_db_problem(w, raw_segment):
    if HOSTED_DB.search(raw_segment):
        return "η εντολή αγγίζει ζωντανή βάση Supabase (host βάσης μέσα στην εντολή)"
    a = tool_args(w, "supabase")
    if a is None:
        return None
    sub = [x for x in a if not x.startswith("-")][:2]
    flags = " ".join(x for x in a if x.startswith("-"))
    remote = "--linked" in flags or "--db-url" in flags
    if len(sub) == 2 and tuple(sub) in SUPABASE_WRITE:
        return f"supabase {sub[0]} {sub[1]} αλλάζει ζωντανό project"
    if sub[:2] == ["db", "push"] and "--local" not in flags and "--dry-run" not in flags:
        return "supabase db push γράφει στη ζωντανή βάση"
    if sub[:2] in (["db", "reset"], ["migration", "up"], ["migration", "squash"], ["storage", "rm"], ["storage", "mv"], ["storage", "cp"]) and remote:
        return f"supabase {sub[0]} {sub[1]} σε ζωντανό project"
    return None

# ---------- Κανόνες του Χρήστη με κώδικα (κιτ 1.31.0) ----------
# 1) Καμία εγγραφή σε ζωντανά δεδομένα από agent. 2) Τείχος: κείμενο του Contractor PNG δεν μπαίνει σε προϊόν προς πώληση.
# 3) Πραγματικά αρχεία πελατών (Excel, CSV, επαφές, σχέδια) δεν ανεβαίνουν στο GitHub.
LIVE_HOSTS = ("app.contractorpng.gr", "contractorpng.gr", "www.contractorpng.gr", "cartel.theparon.gr", "app.theparon.gr")
# Εγγραφές που επιτρέπονται ρητά (απόφαση Χρήστου): οι προτάσεις του back office. Μορφή: (host, μέθοδος, αρχή διαδρομής)
LIVE_WRITE_ALLOW = (("app.contractorpng.gr", "POST", "/api/v1/proposals"),)
HTTP_TOOLS = ("curl", "wget", "http", "https", "xh")
WRITE_METHODS = ("POST", "PUT", "PATCH", "DELETE")
DATA_FLAGS = ("-d", "--data", "--data-raw", "--data-binary", "--data-urlencode", "--json", "-F", "--form", "-T", "--upload-file", "--post-data", "--post-file")
PRODUCT_REPOS = {"paron", "buildpilot", "tallo", "estiasi"}
WALL_TERMS = ("contractorpng", "contractor png", "contractor-png")
WALL_ALLOW_MARK = "agent-kit:allow-wall"
WALL_SKIP = ("docs/agent-kit/", ".claude/", "claude.md", "claude.agent-kit.md", "agents.md")
CLIENT_FILE_EXT = (".xlsx", ".xls", ".xlsm", ".csv", ".vcf", ".dwg", ".dxf", ".mp4", ".mov")


def live_write_problem(w):
    """Εντολή http (curl κ.ά.) που γράφει σε ζωντανή εφαρμογή. Μόνο οι ρητά επιτρεπόμενες διαδρομές περνούν."""
    w = strip_prefix(w)
    if not w or os.path.basename(w[0]) not in HTTP_TOOLS:
        return None
    args = w[1:]
    method = "GET"
    for i, a in enumerate(args):
        if a in ("-X", "--request", "--method") and i + 1 < len(args):
            method = args[i + 1].upper()
        elif a.upper() in WRITE_METHODS and os.path.basename(w[0]) in ("http", "https", "xh"):
            method = a.upper()
        elif a.startswith("-X") and len(a) > 2:
            method = a[2:].upper()
        elif method == "GET" and (a in DATA_FLAGS or any(a.startswith(f + "=") for f in DATA_FLAGS if f.startswith("--"))):
            method = "POST"
    if method not in WRITE_METHODS:
        return None
    for a in args:
        m = re.match(r"^(?:https?://)?([A-Za-z0-9.\-]+)(?::\d+)?(/[^\s'\"?#]*)?", a)
        if not m or "." not in m.group(1):
            continue
        host, path = m.group(1).lower(), m.group(2) or "/"
        if host in LIVE_HOSTS:
            if any(host == h and method == mm and path.startswith(pp) for h, mm, pp in LIVE_WRITE_ALLOW):
                return None
            return f"{method} στη ζωντανή εφαρμογή {host}"
    return None


def product_repo(root):
    """Το repo είναι προϊόν προς πώληση; (από το docs/control/app.json ή το όνομα του φακέλου)."""
    try:
        name = json.load(open(os.path.join(root, "docs/control/app.json"), encoding="utf-8")).get("repo", "")
        base = name.split("/")[-1].lower()
        if base in PRODUCT_REPOS:
            return True
    except Exception:
        pass
    return os.path.basename(os.path.abspath(root)).lower() in PRODUCT_REPOS


def wall_problem(path, text, root):
    """Τείχος: το κείμενο που γράφεται σε προϊόν δεν αναφέρει την εταιρεία του εργοδότη. Επιστρέφει όρο ή None."""
    if not text or not product_repo(root):
        return None
    rel = (path or "").replace("\\", "/").lower()
    if any(k in rel for k in WALL_SKIP) or WALL_ALLOW_MARK in text:
        return None
    t = text.lower()
    for term in WALL_TERMS:
        if term in t:
            return term
    return None


def client_file_problem(w, cwd):
    """`git add` ρητού αρχείου πελάτη (Excel, CSV, επαφές, σχέδια) ή commit με τέτοιο αρχείο στις προσθήκες."""
    w = strip_prefix(w)
    if len(w) < 2 or os.path.basename(w[0]) != "git":
        return None
    i = 1
    while i < len(w) and w[i].startswith("-"):
        i += 2 if w[i] in ("-C", "-c") else 1
    if i >= len(w):
        return None
    if w[i] == "add":
        for a in w[i + 1:]:
            if not a.startswith("-") and a.lower().endswith(CLIENT_FILE_EXT):
                return f"git add του αρχείου «{os.path.basename(a)}» (πιθανά δεδομένα πελάτη)"
    if w[i] == "commit":
        for f in git_out(["diff", "--cached", "--name-only"], cwd).splitlines():
            if f.lower().endswith(CLIENT_FILE_EXT):
                return f"το commit περιέχει το αρχείο «{os.path.basename(f)}» (πιθανά δεδομένα πελάτη)"
    return None


def needs_ok(w, cwd):
    """Ενέργειες που δεν αναιρούνται εύκολα: επιστρέφει λόγο για να ζητηθεί «ναι» του χρήστη, αλλιώς None."""
    w2 = strip_prefix(w)
    if len(w2) >= 2 and os.path.basename(w2[0]) == "git":
        args = list(w2[1:])
        while args and args[0].startswith("-"):
            args = args[2:] if args[0] in ("-C", "-c") and len(args) > 1 else args[1:]
        if args and args[0] == "push":
            for a in args[1:]:
                if a == "--force" or a.startswith("--force-") or (a.startswith("-") and not a.startswith("--") and "f" in a[1:]) \
                        or (not a.startswith("-") and a.startswith("+")):
                    return "force push ξαναγράφει ιστορικό που μπορεί να έχουν άλλοι"
    v = tool_args(w, "vercel")
    if v is not None and ("--prod" in v or "--production" in v or (v[:1] == ["promote"]) or (v[:1] == ["rollback"])):
        return "deploy σε παραγωγή στο Vercel"
    p = tool_args(w, "prisma")
    if p is not None:
        sub = [x for x in p if not x.startswith("-")][:2]
        if sub in (["migrate", "deploy"], ["migrate", "reset"], ["migrate", "resolve"], ["db", "push"], ["db", "execute"]):
            return f"prisma {sub[0]} {sub[1]} αλλάζει βάση (έλεγξε ότι δεν είναι κοινή ή παραγωγής)"
    return None


READ_PREFIX = ("list", "get", "search", "retrieve", "fetch", "read", "describe", "generate_typescript", "query_logs", "check", "find")
WRITE_SQL = re.compile(r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|copy|call|do|merge|vacuum|reindex|comment|set)\b|\bpg_(?:terminate|cancel|sleep)|\b(?:net|cron|vault)\.", re.I)


def mcp_problem(tool, tin):
    """Εργαλεία MCP Supabase/Stripe: η ανάγνωση περνά, κάθε εγγραφή θέλει «ναι»."""
    m = re.match(r"^mcp__(.*?)__(.+)$", tool)
    if not m or not re.search(r"supabase|stripe", m.group(1), re.I):
        return None
    name = m.group(2).lower()
    if name == "execute_sql":
        q = str(tin.get("query", ""))
        body = re.sub(r"--[^\n]*|/\*.*?\*/", " ", q, flags=re.S).strip().rstrip(";")
        if ";" not in body and re.match(r"(?i)^(select|with|explain|show)\b", body) and not WRITE_SQL.search(body):
            return None
        return "εντολή SQL που μπορεί να γράφει στη βάση"
    if name.startswith(READ_PREFIX) or name == "search_docs":
        return None
    return f"το εργαλείο {m.group(2)} γράφει ή χρεώνει στο {m.group(1)}"


def readonly_agents(data):
    """Agents του κιτ που δεν γράφουν αρχεία (πεδίο writes=false στον κατάλογο)."""
    root = data.get("cwd") or os.getcwd()
    for _ in range(6):
        f = os.path.join(root, "docs/agent-kit/catalog.json")
        if os.path.exists(f):
            try:
                return {a["name"] for a in json.load(open(f, encoding="utf-8")) if not a.get("writes", True)}
            except Exception:
                return set()
        root = os.path.dirname(root)
    return set()


def on_pre_tool(data):
    tool = data.get("tool_name", "")
    tin = data.get("tool_input") or {}
    who = data.get("agent_type") or "συντονιστής"
    if tool in ("Bash", "PowerShell"):
        cmd = tin.get("command", "")
        words = split_commands(cmd)
        asks = []
        for w in words:
            secret = secret_git_add(w)
            if secret:
                pre("deny", f"Φρουρός κιτ: {secret} δεν επιτρέπεται ({who}). Τα μυστικά μένουν σε GitHub secrets "
                            "ή .env στον server, ποτέ στο repo. Βάλε το αρχείο στο .gitignore.")
            why = push_target_problem(w, work_dir(data)) or dangerous_rm(w)
            if why:
                pre("deny", f"Φρουρός κιτ: {why} δεν επιτρέπεται ({who}). Οι αλλαγές πάνε με κλάδο και PR· "
                            "το main αλλάζει μόνο με merge που εγκρίνει ο χρήστης.")
            why = remote_db_problem(w, " ".join(w))
            if why:
                pre("deny", f"Φρουρός κιτ: {why} ({who}). Ζωντανή βάση δεν αγγίζεται από agent· δοκίμασε σε τοπική ή "
                            "προσωρινή βάση. Αν το θέλεις πραγματικά, τρέξε την εντολή εσύ με το πρόθεμα «!».")
            why = commit_secret_problem(w, words, work_dir(data))
            if why:
                pre("deny", f"Φρουρός κιτ: {why}. Βγάλε το μυστικό από τον κώδικα (μεταβλητή περιβάλλοντος ή GitHub secret) "
                            f"και άλλαξέ το αν έφυγε ποτέ από τον υπολογιστή. Ψεύτικο κλειδί σε test: πρόσθεσε στη γραμμή «{ALLOW_MARK}».")
            why = live_write_problem(w)
            if why:
                pre("deny", f"Φρουρός κιτ: {why} δεν επιτρέπεται ({who}). Σε ζωντανά δεδομένα δεν γράφει agent· "
                            "διορθώσεις μόνο ως «Πακέτο δεδομένων» που ανεβάζει ο Χρήστης, αφού ελεγχθεί στο live με ανάγνωση.")
            ok = needs_ok(w, work_dir(data)) or client_file_problem(w, work_dir(data))
            if ok:
                asks.append(ok)
        if asks:
            pre("ask", f"Φρουρός κιτ: {asks[0]}. Θέλει ρητό «ναι» του χρήστη.")
        return
    why = mcp_problem(tool, tin)
    if why:
        pre("ask", f"Φρουρός κιτ: {why}. Θέλει ρητό «ναι» του χρήστη (η ανάγνωση περνά ελεύθερα).")
    if tool.endswith("merge_pull_request"):
        pre("ask", "Φρουρός κιτ: merge σημαίνει ότι η αλλαγή φτάνει σε παραγωγή. Θέλει ρητό «ναι» του χρήστη.")
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit") and data.get("agent_id") and data.get("agent_type"):
        if data["agent_type"] in readonly_agents(data):
            pre("deny", f"Φρουρός κιτ: ο agent «{data['agent_type']}» είναι μόνο για ανάγνωση και δεν γράφει αρχεία. "
                        "Η αλλαγή γίνεται από τον συντονιστή ή από agent Ανάπτυξης.")
    if tool == "Read":
        path = tin.get("file_path") or ""
        if is_secret_file(path):
            pre("ask", f"Φρουρός κιτ: η ανάγνωση αρχείου μυστικών ({os.path.basename(path)}) βάζει τα κλειδιά στη συζήτηση. "
                       "Θέλει ρητό «ναι» του χρήστη· συνήθως αρκεί το όνομα της μεταβλητής, όχι η τιμή.")
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = tin.get("file_path") or tin.get("notebook_path") or ""
        text = "\n".join(str(x) for x in (tin.get("content"), tin.get("new_string"), tin.get("new_source"))
                         + tuple(e.get("new_string", "") for e in (tin.get("edits") or []) if isinstance(e, dict)) if x)
        term = wall_problem(path, text, project_dir(data))
        if term:
            pre("deny", f"Φρουρός κιτ: τείχος εταιρείας/προϊόντων. Το κείμενο αναφέρει «{term}» μέσα σε προϊόν προς πώληση ({who}). "
                        "Από τον εργοδότη περνούν μόνο γενικευμένα μαθήματα, ποτέ ονόματα, ποσά ή κώδικας. "
                        f"Αν είναι πράγματι γενικό κείμενο, πρόσθεσε «{WALL_ALLOW_MARK}».")
        if is_secret_file(path):
            pre("ask", f"Φρουρός κιτ: αλλαγή σε αρχείο μυστικών ({os.path.basename(path)}) θέλει ρητό «ναι» του χρήστη.")


def kit_agents(root):
    try:
        cat = json.load(open(os.path.join(root, "docs/agent-kit/catalog.json"), encoding="utf-8"))
        return {a["name"] for a in cat}
    except Exception:
        return set()


def log(root, entry):
    try:
        p = os.path.join(root, LEDGER)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        entry["at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass


def writer_agents(root):
    try:
        cat = json.load(open(os.path.join(root, "docs/agent-kit/catalog.json"), encoding="utf-8"))
        return {a["name"] for a in cat if a.get("writes")}
    except Exception:
        return set()


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").replace("ς", "σ")


SELFGRADE = re.compile(r"(?<![α-ωa-z])(ετοιμ[α-ω]*|ολοκληρωθηκ[α-ω]*|τελειωσ[α-ω]*|δουλευει|all done|ready|done)(?![α-ωa-z])")
NEGATION = re.compile(r"(δεν|οχι|μη|μην|ουτε|not)\s+(\w+\s+)?$")


def self_graded(text):
    """Ευρετική (λέξεις, όχι απόδειξη): ο συγγραφέας δηλώνει μόνος του ότι η δουλειά είναι έτοιμη. Αγνοεί άρνηση («δεν είναι έτοιμο»)."""
    t = fold(text or "")
    for m in SELFGRADE.finditer(t):
        if not NEGATION.search(t[max(0, m.start() - 18):m.start()]):
            return True
    return False


def usage_of(path):
    """Αριθμοί χρήσης του agent από το αρχείο συνομιλίας του: βήματα και tokens. Κανένα περιεχόμενο."""
    tot = {"turns": 0, "tokens_in": 0, "tokens_out": 0, "tokens_cache": 0}
    if not path:
        return tot
    try:
        with open(os.path.expanduser(path), encoding="utf-8", errors="ignore") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if d.get("type") != "assistant":
                    continue
                u = (d.get("message") or {}).get("usage") or {}
                tot["turns"] += 1
                tot["tokens_in"] += int(u.get("input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0)
                tot["tokens_out"] += int(u.get("output_tokens") or 0)
                tot["tokens_cache"] += int(u.get("cache_read_input_tokens") or 0)
    except Exception:
        pass
    return tot


def has_mark(text):
    return any(m in text for m in REPORT_MARKS)


def transcript_has_report(path):
    """Ο agent μπορεί να παραδώσει την αναφορά με εργαλείο (SubagentHandback) αντί για κείμενο: κοιτά τα τελευταία
    μηνύματα του ίδιου του agent στο αρχείο του (όχι τις οδηγίες του, που περιέχουν κι αυτές τη λέξη)."""
    if not path:
        return False  # δεν υπάρχει αρχείο: κρίνουμε μόνο από το τελευταίο μήνυμα
    try:
        with open(os.path.expanduser(path), encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()[-400:]
    except Exception:
        return True  # δεν μπορούμε να ελέγξουμε: δεν μπλοκάρουμε
    said = []
    for line in lines:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") != "assistant":
            continue
        for c in (d.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "text":
                said.append(c.get("text", ""))
            elif isinstance(c, dict) and c.get("type") == "tool_use":
                said.append(json.dumps(c.get("input", {}), ensure_ascii=False))
    return has_mark("\n".join(said[-6:]))


def on_subagent(data, event):
    root = project_dir(data)
    agent = data.get("agent_type", "")
    entry = {"event": "start" if event == "SubagentStart" else "stop", "agent": agent, "id": data.get("agent_id", "")}
    if event == "SubagentStart":
        log(root, entry)
        return
    kit = agent in kit_agents(root)
    last = data.get("last_assistant_message") or ""
    has_report = has_mark(last) or transcript_has_report(data.get("agent_transcript_path", ""))
    entry.update({"kit": kit, "report": has_report})
    if kit:
        entry.update(usage_of(data.get("agent_transcript_path", "")))
    graded = kit and has_report and agent in writer_agents(root) and self_graded(last)
    if graded:
        entry["selfgrade"] = True
    log(root, entry)
    if kit and not has_report and not data.get("stop_hook_active"):
        out({"decision": "block",
             "reason": "Το τελικό μήνυμα πρέπει να είναι η αναφορά σου κατά το πρότυπο του docs/reports/README.md, "
                       "που ξεκινά με «**Συμπέρασμα:**». Γράψ' την τώρα, χωρίς νέα δουλειά."})
    if graded and not data.get("stop_hook_active"):
        out({"decision": "block",
             "reason": "Ο συγγραφέας δεν βαθμολογεί τη δουλειά του. Ξαναγράψε την αναφορά ως «ΠΑΡΑΔΟΣΗ ΓΙΑ ΕΛΕΓΧΟ»: μόνο γεγονότα "
                       "(τι άλλαξε, ποιες εντολές έτρεξες και τι βγήκε, τι ΔΕΝ ελέγχθηκε), χωρίς «έτοιμο», «ολοκληρώθηκε» ή «δουλεύει». "
                       "Το «έτοιμο» το λέει μόνο ο συντονιστής, μετά από ανεξάρτητο ελεγκτή. Γράψ' την τώρα, χωρίς νέα δουλειά."})


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    except Exception:
        sys.exit(0)
    event = data.get("hook_event_name", "")
    try:
        if event == "PreToolUse":
            on_pre_tool(data)
        elif event in ("SubagentStart", "SubagentStop"):
            on_subagent(data, event)
    except SystemExit:
        raise
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
