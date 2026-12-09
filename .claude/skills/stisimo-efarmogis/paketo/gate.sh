#!/usr/bin/env bash
# Πύλη Π1/Π3: τρέχει τους φρουρούς της εφαρμογής και γράφει την «ΠΑΡΑΔΟΣΗ ΓΙΑ ΕΛΕΓΧΟ» στο docs/PARADOSI-GIA-ELEGXO.md.
# Προσθέτεις εδώ ΚΑΘΕ φρουρό που φτιάχνεται (συνέπεια ποσών, σειρά, διάταξη, δύο εκτελέσεις, N+1)· κάθε λάθος χρήστη → νέα γραμμή (S12).
set -u
cd "$(dirname "$0")"
OUT=docs/PARADOSI-GIA-ELEGXO.md
fail=0
{ echo "# ΠΑΡΑΔΟΣΗ ΓΙΑ ΕΛΕΓΧΟ"; echo "Ώρα (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo; } > "$OUT"
SK=.claude/skills/stisimo-efarmogis/nea.py
if [ -f "$SK" ]; then
  if python3 -I "$SK" verify . >> "$OUT" 2>&1; then echo "Σκελετός (S1–S5): ΟΚ" >> "$OUT"; else echo "Σκελετός (S1–S5): ΣΦΑΛΜΑ" >> "$OUT"; fail=1; fi
else
  echo "Σκελετός: ΔΕΝ ΕΛΕΓΧΘΗΚΕ (λείπει το κιτ· τρέξε install.sh)" >> "$OUT"; fail=1
fi
# --- Φρουροί εφαρμογής (προσθήκη εδώ) ---
echo "Φρουροί Π3 (συνέπεια, σειρά, διάταξη, δύο εκτελέσεις, N+1): ΔΕΝ ΥΠΑΡΧΟΥΝ ΑΚΟΜΑ — Π3 ΑΝΟΙΧΤΗ" >> "$OUT"
cat "$OUT"
exit $fail
