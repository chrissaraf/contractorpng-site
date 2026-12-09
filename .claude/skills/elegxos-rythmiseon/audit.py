#!/usr/bin/env python3
"""Έλεγχος ρυθμίσεων Claude Code μιας εφαρμογής (μόνο ανάγνωση).
    python3 -I .claude/skills/elegxos-rythmiseon/audit.py [φάκελος-εφαρμογής]
Εξοδος: γραμμές [ΣΦΑΛΜΑ]/[ΠΡΟΣΟΧΗ] με ID κανόνα· exit 1 αν υπάρχει ΣΦΑΛΜΑ. Δεν τυπώνει ποτέ τιμές μυστικών."""
import json, os, re, sys

app = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
out = []


def add(level, rid, msg):
    out.append(f"[{level}] {rid}: {msg}")


def load(rel):
    p = os.path.join(app, rel)
    if not os.path.exists(p):
        return None, None
    raw = open(p, encoding="utf-8").read()
    try:
        return json.loads(raw), raw
    except ValueError:
        add("ΣΦΑΛΜΑ", "R1", f"{rel}: δεν είναι έγκυρο JSON (το Claude Code θα το αγνοήσει)")
        return None, raw


SECRET = [r"sk-ant-[A-Za-z0-9_-]{10,}", r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"AKIA[0-9A-Z]{16}",
          r"sk_live_[A-Za-z0-9]{10,}", r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}"]
all_cfg = []
for rel in (".claude/settings.json", ".claude/settings.local.json", ".mcp.json"):
    data, raw = load(rel)
    if raw is None:
        continue
    all_cfg.append(rel)
    for rx in SECRET:
        if re.search(rx, raw):
            add("ΣΦΑΛΜΑ", "R5", f"{rel}: μοιάζει με μυστικό κλειδί μέσα στο αρχείο (δεν εμφανίζεται)· βάλτο σε μεταβλητή περιβάλλοντος")
            break
    if not isinstance(data, dict):
        continue
    perm = data.get("permissions") or {}
    for a in perm.get("allow", []) or []:
        if a in ("*", "Bash", "Bash(*)", "Bash(*:*)") or re.fullmatch(r"Bash\((sudo|rm|curl|wget)[^)]*\*\)", a):
            add("ΣΦΑΛΜΑ", "R2", f"{rel}: πολύ ευρύ δικαίωμα allow «{a}»")
    if perm.get("defaultMode") == "bypassPermissions" or data.get("skipDangerousModePermissionPrompt"):
        add("ΣΦΑΛΜΑ", "R3", f"{rel}: απενεργοποιημένα τα δικαιώματα (bypassPermissions)")
    if data.get("enableAllProjectMcpServers") is True:
        add("ΠΡΟΣΟΧΗ", "R4", f"{rel}: enableAllProjectMcpServers=true εγκρίνει αυτόματα κάθε MCP του repo")
    for ev, groups in (data.get("hooks") or {}).items():
        for g in groups or []:
            for h in g.get("hooks", []):
                m = re.search(r'\$CLAUDE_PROJECT_DIR/(\.claude/hooks/[\w.-]+)', h.get("command", ""))
                if m and not os.path.exists(os.path.join(app, m.group(1))):
                    add("ΣΦΑΛΜΑ", "R6", f"{rel}: το hook {ev} δείχνει σε αρχείο που λείπει ({m.group(1)})")
    for name, srv in (data.get("mcpServers") or {}).items():
        cmd = " ".join([str(srv.get("command", ""))] + [str(x) for x in srv.get("args", [])])
        if "npx" in cmd and not re.search(r"@\d+\.\d+", cmd):
            add("ΠΡΟΣΟΧΗ", "R7", f"{rel}: MCP «{name}» τρέχει npx χωρίς καρφωμένη έκδοση (@latest ή τίποτα)")

s_data, _ = load(".claude/settings.json")
if os.path.isdir(os.path.join(app, ".claude/agents")):
    if not os.path.exists(os.path.join(app, ".claude/hooks/agent-kit-guard.py")):
        add("ΠΡΟΣΟΧΗ", "R8", "κιτ χωρίς φρουρό (agent-kit-guard.py): τίποτα δεν σταματά push στο main ή εγγραφές σε live")
    elif s_data is not None and "agent-kit-guard.py" not in json.dumps(s_data.get("hooks", {})):
        add("ΣΦΑΛΜΑ", "R8", "ο φρουρός υπάρχει αλλά δεν είναι δηλωμένος στο settings.json (δεν τρέχει)")
gi = os.path.join(app, ".gitignore")
if os.path.exists(os.path.join(app, ".claude/settings.local.json")):
    if not os.path.exists(gi) or "settings.local.json" not in open(gi, encoding="utf-8").read():
        add("ΠΡΟΣΟΧΗ", "R9", ".claude/settings.local.json δεν είναι στο .gitignore")

print("\n".join(out) if out else "ΟΚ · κανένα εύρημα στα αρχεία: " + (", ".join(all_cfg) or "(δεν βρέθηκε ρύθμιση)"))
sys.exit(1 if any(l.startswith("[ΣΦΑΛΜΑ]") for l in out) else 0)
