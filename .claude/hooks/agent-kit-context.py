#!/usr/bin/env python3
"""Φρένο context του κιτ agents (UserPromptSubmit hook). Ποτέ δεν μπλοκάρει.

Διαβάζει από το τέλος του transcript της συνεδρίας το τελευταίο «usage» (input + cache) = πόσο μεγάλο είναι τώρα το context.
Όταν περάσει το όριο προειδοποίησης (προεπιλογή 120.000 tokens) και ξανά στο όριο handoff (150.000) δίνει στον συντονιστή
μία οδηγία: γράψε handoff σε αρχείο και πρότεινε νέα συνεδρία, γιατί τα μακριά threads καίνε το όριο χρήσης.
Κάθε όριο ειδοποιεί ΜΙΑ φορά ανά συνεδρία. Ρυθμίσεις (προαιρετικά, env): AGENT_KIT_CONTEXT_WARN, AGENT_KIT_CONTEXT_HANDOFF,
AGENT_KIT_CONTEXT=off για απενεργοποίηση. Δεν αποθηκεύει κείμενο συνομιλίας· μόνο ένα μικρό αρχείο κατάστασης στο προσωρινό φάκελο.
"""
import json, os, sys, tempfile

TAIL_BYTES = 400_000


def last_usage(path):
    """Μέγεθος context από το τελευταίο μήνυμα assistant με usage. None αν δεν βρεθεί."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            f.seek(max(0, size - TAIL_BYTES))
            data = f.read().decode("utf-8", "ignore")
    except OSError:
        return None
    for line in reversed(data.splitlines()):
        if '"usage"' not in line:
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        msg = obj.get("message") if isinstance(obj, dict) else None
        usage = (msg or {}).get("usage") if isinstance(msg, dict) else None
        if isinstance(usage, dict):
            total = sum(int(usage.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            if total:
                return total
    return None


def main():
    if os.environ.get("AGENT_KIT_CONTEXT", "").lower() == "off":
        return
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    path, sid = event.get("transcript_path"), str(event.get("session_id") or "x")
    if not path:
        return
    used = last_usage(path)
    if not used:
        return
    warn = int(os.environ.get("AGENT_KIT_CONTEXT_WARN", "120000"))
    handoff = int(os.environ.get("AGENT_KIT_CONTEXT_HANDOFF", "150000"))
    state_path = os.path.join(tempfile.gettempdir(), "agent-kit-ctx-" + "".join(c for c in sid if c.isalnum() or c in "-_")[:60] + ".json")
    try:
        state = json.load(open(state_path))
    except (OSError, ValueError):
        state = {}
    level = "handoff" if used >= handoff else "warn" if used >= warn else None
    if not level or state.get(level):
        return
    state[level] = True
    try:
        json.dump(state, open(state_path, "w"))
    except OSError:
        pass
    k = used // 1000
    if level == "handoff":
        text = (f"ΦΡΕΝΟ CONTEXT: η συνεδρία είναι ~{k}k tokens (όριο handoff {handoff // 1000}k). Τελείωσε το τρέχον βήμα, γράψε handoff σε αρχείο "
                "(τι έγινε, τι μένει, διαδρομές, εκκρεμότητες) και πες στον χρήστη σε μία γραμμή να συνεχίσει σε νέα συνεδρία. "
                "Μην ξεκινήσεις νέο θέμα εδώ: τα μακριά threads καίνε το όριο χρήσης.")
    else:
        text = (f"ΦΡΕΝΟ CONTEXT: η συνεδρία είναι ~{k}k tokens και πλησιάζει το όριο handoff ({handoff // 1000}k). "
                "Μην φορτώνεις νέα θέματα ή μεγάλα αρχεία· τελείωσε το τρέχον θέμα και ετοίμασε handoff.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
