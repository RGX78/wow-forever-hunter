#!/usr/bin/env python3
"""Auto-fix daty w sciaga-hunter.html (cron straznika).

Powod: robot VPS przy '— no sheet change' nie aktualizuje daty (prompt 12c4a3f
nie jest wgrany, bo Hostinger blokuje ruch przychodzacy). Zamiast czekac na
reczna interwencje: jesli w RAPORTY.md jest nowszy wpis niz najnowsza data
w sciadze, podmiemy oba wystapienia (naglowek + stopka) i pushujemy.

Bezpieczniki:
  - podmieniamy TYLKO date, ktora wystepuje dokladnie 2 razy (naglowek + stopka)
  - tylko gdy data z raportu jest NOWSZA niz ta w sciadze
  - jesli cokolwiek sie nie zgadza -> exit 0 (cicho, bez zmian)
"""
import io
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime

REPO = r"F:/HERMES_ORION/projects/wow-forever-hunter"
SHEET = REPO + "/sciaga-hunter.html"
INDEX = REPO + "/index.html"
RAPORTY = REPO + "/RAPORTY.md"

DATE_RE = re.compile(r"\b(\d{2}\.\d{2}\.\d{4})\b")
HEAD_RE = re.compile(r"^## (\d{4}-\d{2}-\d{2}) ", re.M)


def newest_report_date():
    txt = io.open(RAPORTY, encoding="utf-8", newline="").read()
    heads = HEAD_RE.findall(txt)
    if not heads:
        return None
    return max(datetime.strptime(h, "%Y-%m-%d").date() for h in heads)


def main():
    try:
        rdate = newest_report_date()
        if rdate is None:
            return 0

        txt = io.open(SHEET, encoding="utf-8", newline="").read()
        counts = Counter(DATE_RE.findall(txt))
        cand = [d for d, n in counts.items() if n == 2]
        if not cand:
            return 0
        old = max(cand, key=lambda d: datetime.strptime(d, "%d.%m.%Y"))
        old_dt = datetime.strptime(old, "%d.%m.%Y").date()

        if rdate <= old_dt:
            return 0

        new = rdate.strftime("%d.%m.%Y")
        n = txt.count(old)
        if n != 2:
            return 0
        txt = txt.replace(old, new)

        io.open(SHEET, "w", encoding="utf-8", newline="").write(txt)
        io.open(INDEX, "w", encoding="utf-8", newline="").write(txt)

        msg = f"fix(sheet): date {new} (auto-fix: robot left {old} on a no-change run)"
        run = lambda args: subprocess.run(args, cwd=REPO, capture_output=True, text=True)
        run(["git", "add", "sciaga-hunter.html", "index.html"])
        run(["git", "-c", "user.email=orion@local", "-c", "user.name=Orion",
             "commit", "-q", "-m", msg])
        run(["git", "push", "-q", "origin", "master"])
        print(f"auto-fix: {old} -> {new} ({rdate})")
        return 0
    except Exception as e:  # nie wywalaj cronu
        sys.stderr.write(f"auto-fix blad: {e}\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
