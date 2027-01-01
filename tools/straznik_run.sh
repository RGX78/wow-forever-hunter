#!/usr/bin/env bash
# Straznik sciagi huntera — wersja uruchamiana przez cron.
# 1) bierze najnowszy stan z GitHuba, 2) odpala deterministyczne testy spojnosci.
# Kod wyjscia: 0 = OK (lub tylko ostrzezenia), 1 = ALERTY.
set -uo pipefail

REPO="F:/HERMES_ORION/projects/wow-forever-hunter"
SCRIPT="$REPO/tools/straznik.py"

cd "$REPO" || { echo "brak repo $REPO"; exit 1; }

git fetch -q origin 2>/dev/null
if ! git pull -q origin master 2>/dev/null; then
  echo "(git pull nie przeszedl — sprawdzam to, co jest lokalnie)"
fi

python "$SCRIPT" --quiet > /tmp/straznik_out_$$ 2>&1
RC=$?
OUT=$(cat /tmp/straznik_out_$$ 2>/dev/null)

# Relay (cron 5 */5 min) potrafi dogonic raporty_state.json chwile PO naszej kontroli.
# Wtedy straznik widzi "RAPORTY.md=N vs delivered=N-1" i alarmuje falszywie.
# Przy takim rozjezdzie poczekaj 120 s i sprawdz raz jeszcze.
if [ "$RC" -ne 0 ] && printf '%s' "$OUT" | grep -qi "rozjechany"; then
  sleep 120
  python "$SCRIPT" --quiet > /tmp/straznik_out_$$ 2>&1
  RC=$?
  OUT=$(cat /tmp/straznik_out_$$ 2>/dev/null)
fi

# AUTO-FIX daty (01.01.2027): robot VPS przy '— no sheet change' nie rusza daty
# (prompt 12c4a3f nie wgrany — Hostinger blokuje ruch przychodzacy). Gdy straznik
# zglosi alert o dacie, poprawiamy ja automatycznie i sprawdzamy raz jeszcze.
if [ "$RC" -ne 0 ] && printf '%s' "$OUT" | grep -qi "sciaga ma date"; then
  python "$REPO/tools/auto_fix_date.py" > /tmp/straznik_fix_$$ 2>&1
  cat /tmp/straznik_fix_$$ 2>/dev/null
  rm -f /tmp/straznik_fix_$$
  python "$SCRIPT" --quiet > /tmp/straznik_out_$$ 2>&1
  RC=$?
  OUT=$(cat /tmp/straznik_out_$$ 2>/dev/null)
fi
rm -f /tmp/straznik_out_$$

[ -n "$OUT" ] && printf '%s\n' "$OUT"
exit "$RC"
